#!/usr/bin/env python3
"""
Case 4 - Monte Carlo season simulator (Premier League, Manchester United focus).

Model (identical to the companion Excel workbook):
  * Team attack/defence = goals for/against relative to what an average team would have scored/conceded
    against the same opponents, shrunk toward 1.0 with k "pseudo-matches" of league-average form
    (this is how promoted clubs' thin data is handled), refined by opponent-adjustment passes.
  * lambda_home = g * HOME * att_home * def_away ;  lambda_away = g * AWAY * att_away * def_home
    where g is the average goals per team per match and HOME/AWAY come from the played matches.
  * Goals ~ independent Poisson. Remaining fixtures are simulated, added to the played table, and
    ranked by points, goal difference, goals scored, then a random draw.

Usage:  python epl_simulator.py --played epl_played.csv --remaining epl_remaining.csv
"""
import argparse, json, os, sys
import numpy as np
import pandas as pd
from scipy.stats import poisson
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEED = 42  # master seed (documented in README)

# --------------------------------------------------------------------------- data
COLS = {
    "date": ["date", "matchdate", "kickoff"],
    "home": ["hometeam", "home", "home_team", "team_home"],
    "away": ["awayteam", "away", "away_team", "team_away"],
    "hg":   ["fthg", "homegoals", "home_goals", "hg", "hgoals"],
    "ag":   ["ftag", "awaygoals", "away_goals", "ag", "agoals"],
}

def _read(path):
    freeze = None
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            if line.lstrip().startswith("#"):
                freeze = freeze or line.strip()
    df = pd.read_csv(path, comment="#", skip_blank_lines=True)
    norm = {c: c.strip().lower().replace(" ", "") for c in df.columns}
    out = {}
    for key, cands in COLS.items():
        hit = [c for c, n in norm.items() if n in cands]
        if hit: out[key] = df[hit[0]]
    return df, out, freeze

def load(played_path, remaining_path):
    _, p, fz1 = _read(played_path)
    _, r, fz2 = _read(remaining_path)
    for k in ("home", "away", "hg", "ag"):
        if k not in p: sys.exit(f"Could not find a '{k}' column in {played_path}. Columns found: {list(p)}")
    for k in ("home", "away"):
        if k not in r: sys.exit(f"Could not find a '{k}' column in {remaining_path}.")
    played = pd.DataFrame({"home": p["home"].str.strip(), "away": p["away"].str.strip(),
                           "hg": p["hg"].astype(int), "ag": p["ag"].astype(int)})
    played["date"] = pd.to_datetime(p["date"], dayfirst=True, errors="coerce") if "date" in p else pd.NaT
    rem = pd.DataFrame({"home": r["home"].str.strip(), "away": r["away"].str.strip()})
    rem["date"] = pd.to_datetime(r["date"], dayfirst=True, errors="coerce") if "date" in r else pd.NaT
    played = played.dropna(subset=["home", "away"]).reset_index(drop=True)
    rem = rem.dropna(subset=["home", "away"]).reset_index(drop=True)
    teams = sorted(set(played.home) | set(played.away))
    missing = (set(rem.home) | set(rem.away)) - set(teams)
    if missing: sys.exit(f"Teams in remaining fixtures with no played matches: {missing}")
    return played, rem, teams, (fz1 or fz2)

# --------------------------------------------------------------------------- model
def fit(played, teams, k=6.0, hfa_scale=1.0, goal_scale=1.0, passes=2, half_life_days=None):
    """Return dict with ratings and league constants. Optional exponential time-decay weights."""
    idx = {t: i for i, t in enumerate(teams)}; n = len(teams)
    h = played.home.map(idx).to_numpy(); a = played.away.map(idx).to_numpy()
    hg = played.hg.to_numpy(float); ag = played.ag.to_numpy(float)
    if half_life_days and played.date.notna().all():
        age = (played.date.max() - played.date).dt.days.to_numpy(float)
        w = 0.5 ** (age / half_life_days)
    else:
        w = np.ones(len(played))
    H = np.average(hg, weights=w); A = np.average(ag, weights=w)
    g = (H + A) / 2 * goal_scale
    hm = (H / ((H + A) / 2)) * hfa_scale          # home multiplier
    am = (A / ((H + A) / 2)) / hfa_scale          # away multiplier
    gf = np.bincount(h, w * hg, n) + np.bincount(a, w * ag, n)
    ga = np.bincount(h, w * ag, n) + np.bincount(a, w * hg, n)
    ng = np.bincount(h, w, n) + np.bincount(a, w, n)
    att = (gf + k * g) / (ng * g + k * g)
    dfn = (ga + k * g) / (ng * g + k * g)
    for _ in range(passes):
        ad = k * g + np.bincount(h, w * g * hm * dfn[a], n) + np.bincount(a, w * g * am * dfn[h], n)
        dd = k * g + np.bincount(h, w * g * am * att[a], n) + np.bincount(a, w * g * hm * att[h], n)
        att, dfn = (gf + k * g) / ad, (ga + k * g) / dd
    return dict(teams=teams, idx=idx, att=att, dfn=dfn, g=g, hm=hm, am=am, H=H, A=A, gf=gf, ga=ga, n=ng)

def lambdas(model, rem):
    h = rem.home.map(model["idx"]).to_numpy(); a = rem.away.map(model["idx"]).to_numpy()
    lh = model["g"] * model["hm"] * model["att"][h] * model["dfn"][a]
    la = model["g"] * model["am"] * model["att"][a] * model["dfn"][h]
    return h, a, lh, la

def match_probs(lh, la, maxg=10):
    gr = np.arange(maxg + 1)
    M = poisson.pmf(gr[None, :, None], lh[:, None, None]) * poisson.pmf(gr[None, None, :], la[:, None, None])
    M /= M.sum(axis=(1, 2), keepdims=True)
    ph = np.array([np.tril(m, -1).sum() for m in M]); pd_ = np.array([np.trace(m) for m in M])
    return ph, pd_, 1 - ph - pd_

def current_table(played, teams):
    idx = {t: i for i, t in enumerate(teams)}; n = len(teams)
    h = played.home.map(idx).to_numpy(); a = played.away.map(idx).to_numpy()
    hg = played.hg.to_numpy(); ag = played.ag.to_numpy()
    pts = (np.bincount(h, 3 * (hg > ag) + (hg == ag), n) + np.bincount(a, 3 * (ag > hg) + (hg == ag), n)).astype(np.int64)
    gf = (np.bincount(h, hg, n) + np.bincount(a, ag, n)).astype(np.int64)
    ga = (np.bincount(h, ag, n) + np.bincount(a, hg, n)).astype(np.int64)
    return pts, gf, ga

# --------------------------------------------------------------------------- simulation
def inv_cdf_draw(u, lam, maxg=20):
    """Poisson draws by inverse CDF: goals = #{k : CDF(k) < u}. u: (N, F); lam: (F,). Fast and exact up to maxg."""
    cdf = poisson.cdf(np.arange(maxg + 1)[None, :], lam[:, None])        # (F, maxg+1)
    out = np.empty(u.shape, dtype=np.int16)
    for f in range(u.shape[1]):
        out[:, f] = np.searchsorted(cdf[f], u[:, f], side="left")
    return out

def simulate_positions(h, a, lh, la, base, n_teams, U, tb):
    """U: (N, F, 2) uniforms (common random numbers across scenarios); tb: (N, T) tie-break uniforms.
    Returns positions array (N, T), 1 = champion, and final points (N, T)."""
    N = U.shape[0]
    hg = inv_cdf_draw(U[:, :, 0], lh); ag = inv_cdf_draw(U[:, :, 1], la)   # inverse-CDF Poisson draws
    bpts, bgf, bga = base
    pts = np.tile(bpts, (N, 1)).astype(np.int64); gf = np.tile(bgf, (N, 1)).astype(np.int64); ga = np.tile(bga, (N, 1)).astype(np.int64)
    hp = 3 * (hg > ag) + (hg == ag); ap = 3 * (ag > hg) + (hg == ag)
    for t in range(n_teams):
        mh, ma = (h == t), (a == t)
        pts[:, t] += hp[:, mh].sum(1) + ap[:, ma].sum(1)
        gf[:, t] += hg[:, mh].sum(1) + ag[:, ma].sum(1)
        ga[:, t] += ag[:, mh].sum(1) + hg[:, ma].sum(1)
    key = pts * 10_000_000 + (gf - ga + 500) * 10_000 + gf + tb      # points > GD > GF > random
    order = np.argsort(-key, axis=1)
    pos = np.empty_like(order); rows = np.arange(N)[:, None]
    pos[rows, order] = np.arange(1, n_teams + 1)[None, :]
    return pos, pts

def run_scenario(played, rem, teams, focus_i, U, tb, topn=4, rel=3, focus_att=1.0, focus_def=1.0, **fit_kw):
    m = fit(played, teams, **fit_kw)
    if focus_att != 1.0 or focus_def != 1.0:
        m["att"] = m["att"].copy(); m["dfn"] = m["dfn"].copy()
        m["att"][focus_i] *= focus_att; m["dfn"][focus_i] *= focus_def
    h, a, lh, la = lambdas(m, rem)
    pos, pts = simulate_positions(h, a, lh, la, current_table(played, teams), len(teams), U, tb)
    p = pos[:, focus_i]
    return dict(p_top=float((p <= topn).mean()), p_rel=float((p >= len(teams) - rel + 1).mean()),
                mean_pos=float(p.mean()), mean_pts=float(pts[:, focus_i].mean()), pos=p, pts=pts[:, focus_i], model=m)

# --------------------------------------------------------------------------- reporting
def plot_distribution(dist, team, topn, n_rel_start, pt, pr, N, path):
    """Executive chart: green = top N, grey = mid-table, red = relegation. Legend sits on the emptier side."""
    from matplotlib.patches import Patch
    T = len(dist)
    fig, ax = plt.subplots(figsize=(10, 5.2))
    pcts = dist.probability * 100
    cols = ["#2E7D32" if p <= topn else "#C62828" if p >= n_rel_start else "#9E9E9E" for p in dist.position]
    bars = ax.bar(dist.position, pcts, color=cols, width=0.8)
    for b, v in zip(bars, pcts):
        if v >= 1: ax.text(b.get_x() + b.get_width() / 2, v + 0.25, f"{v:.0f}%", ha="center", fontsize=9)
    ax.set_ylim(0, pcts.max() * 1.25)
    ax.set_xticks(dist.position); ax.set_xlabel("Final league position (1 = champions)"); ax.set_ylabel("Chance of finishing there (%)")
    ax.set_title(f"Where will {team} finish?  Chance of each final position", fontsize=13, fontweight="bold", loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    mean_pos = float((dist.position * dist.probability).sum())
    ax.legend(handles=[Patch(color="#2E7D32", label=f"Top {topn}: {pt:.0%}"),
                       Patch(color="#9E9E9E", label=f"Mid-table: {1 - pt - pr:.0%}"),
                       Patch(color="#C62828", label=f"Relegated: {pr:.0%}")],
              frameon=False, loc="upper left" if mean_pos > T / 2 else "upper right")
    fig.text(0.01, 0.01, f"Based on {N:,} simulated rest-of-seasons from the season as it stands.", fontsize=8, color="gray")
    fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(path, dpi=200); plt.close(fig)

def ci(p, n): return 1.96 * np.sqrt(p * (1 - p) / n)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--played", default="epl_played.csv"); ap.add_argument("--remaining", default="epl_remaining.csv")
    ap.add_argument("--team", default="Man United"); ap.add_argument("--n-sims", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=SEED); ap.add_argument("--outdir", default="outputs")
    ap.add_argument("--topn", type=int, default=4); ap.add_argument("--rel", type=int, default=3)
    args = ap.parse_args(); os.makedirs(args.outdir, exist_ok=True)

    played, rem, teams, freeze = load(args.played, args.remaining)
    if args.team not in teams: sys.exit(f"Focus team '{args.team}' not found. Teams: {teams}")
    fi = teams.index(args.team); T = len(teams); N = args.n_sims
    print(f"Freeze note: {freeze}\nPlayed matches: {len(played)} | Remaining fixtures: {len(rem)} | Teams: {T} | Seed: {args.seed}")
    if T != 20: print("WARNING: expected 20 teams.")

    rng = np.random.default_rng(args.seed)
    U = rng.random((N, len(rem), 2)); tb = rng.random((N, T))

    # ---- base case
    base = run_scenario(played, rem, teams, fi, U, tb, args.topn, args.rel)
    m = base["model"]; pos = base["pos"]
    ratings = pd.DataFrame({"team": teams, "played": m["n"].astype(int), "GF": m["gf"].astype(int), "GA": m["ga"].astype(int),
                            "attack": m["att"], "defence": m["dfn"]}).sort_values("attack", ascending=False)
    ratings.to_csv(f"{args.outdir}/team_ratings.csv", index=False)
    h, a, lh, la = lambdas(m, rem); ph, pdw, pa = match_probs(lh, la)
    pd.DataFrame({"date": rem.date, "home": rem.home, "away": rem.away, "xG_home": lh, "xG_away": la,
                  "P_home": ph, "P_draw": pdw, "P_away": pa}).to_csv(f"{args.outdir}/match_predictions.csv", index=False)
    dist = pd.DataFrame({"position": np.arange(1, T + 1)})
    dist["probability"] = [(pos == p).mean() for p in dist.position]
    dist["cumulative"] = dist.probability.cumsum(); dist.to_csv(f"{args.outdir}/position_distribution.csv", index=False)

    n_rel_start = T - args.rel + 1
    pt, pr = base["p_top"], base["p_rel"]
    mode = int(dist.position[dist.probability.idxmax()])
    summary = dict(team=args.team, seed=args.seed, n_sims=N, freeze_note=freeze,
                   p_top=pt, p_top_ci95=ci(pt, N), p_rel=pr, p_rel_ci95=ci(pr, N),
                   mode_position=mode, mode_prob=float(dist.probability.max()),
                   mean_position=float(pos.mean()), median_position=float(np.median(pos)),
                   pos_10th=float(np.percentile(pos, 10)), pos_90th=float(np.percentile(pos, 90)),
                   mean_points=float(base["pts"].mean()), pts_10th=float(np.percentile(base["pts"], 10)), pts_90th=float(np.percentile(base["pts"], 90)))
    print(json.dumps(summary, indent=2))

    plot_distribution(dist, args.team, args.topn, n_rel_start, pt, pr, N, f"{args.outdir}/finishing_position_distribution.png")

    # ---- convergence: running estimate, CI band, and independent-seed replicates
    inside = (pos <= args.topn).astype(float); cs = np.cumsum(inside)
    grid = np.unique(np.round(np.geomspace(100, N, 40)).astype(int))
    run = cs[grid - 1] / grid; half = ci(run, grid)
    conv = pd.DataFrame({"n_sims": grid, "p_top": run, "lo95": np.clip(run - half, 0, 1), "hi95": np.clip(run + half, 0, 1)})
    conv.to_csv(f"{args.outdir}/convergence_table.csv", index=False)
    reps = []
    for s in range(1, 6):                                   # 5 independent seeds at full N
        r2 = np.random.default_rng(args.seed + 1000 * s)
        reps.append(run_scenario(played, rem, teams, fi, r2.random((N, len(rem), 2)), r2.random((N, T)), args.topn, args.rel)["p_top"])
    half1, half2 = inside[: N // 2].mean(), inside[N // 2:].mean()
    summary.update(replicate_seeds_p_top=reps, replicate_range=float(max(reps) - min(reps)), split_half=[float(half1), float(half2)])
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.plot(conv.n_sims, conv.p_top * 100, color="#1F3864", lw=2, label="Running estimate")
    ax.fill_between(conv.n_sims, conv.lo95 * 100, conv.hi95 * 100, color="#1F3864", alpha=0.15, label="95% Monte Carlo interval")
    ax.scatter([N] * len(reps), np.array(reps) * 100, color="#C62828", zorder=5, s=25, label="5 independent re-runs (different seeds)")
    ax.set_xscale("log"); ax.set_xlabel("Number of simulations (log scale)"); ax.set_ylabel(f"P(top {args.topn}) (%)")
    ax.set_title(f"Convergence of top-{args.topn} probability", loc="left", fontweight="bold"); ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig(f"{args.outdir}/convergence.png", dpi=200); plt.close(fig)
    print(f"\nConvergence: P(top{args.topn}) = {pt:.4f} ± {ci(pt, N):.4f} (95% MC). 5 re-seeded runs range {min(reps):.4f}-{max(reps):.4f}; split halves {half1:.4f}/{half2:.4f}")

    # ---- sensitivity (one assumption at a time, common random numbers => differences are due to the assumption)
    base_kw = dict(k=6.0, hfa_scale=1.0, goal_scale=1.0, passes=2, half_life_days=None)
    scen = [
        ("Shrinkage k (prior strength)", "k = 2", dict(k=2.0)), ("Shrinkage k (prior strength)", "k = 12", dict(k=12.0)),
        ("Home-advantage size", "HFA x0.85", dict(hfa_scale=0.85)), ("Home-advantage size", "HFA x1.15", dict(hfa_scale=1.15)),
        ("Overall scoring rate", "goals x0.95", dict(goal_scale=0.95)), ("Overall scoring rate", "goals x1.05", dict(goal_scale=1.05)),
        ("Opponent adjustment", "none (raw ratings)", dict(passes=0)),
        ("Recency weighting", "half-life 60 days", dict(half_life_days=60)), ("Recency weighting", "half-life 120 days", dict(half_life_days=120)),
        (f"{args.team} true strength", "attack -10%", dict(focus_att=0.90)), (f"{args.team} true strength", "attack +10%", dict(focus_att=1.10)),
        (f"{args.team} true strength", "defence 10% leakier", dict(focus_def=1.10)), (f"{args.team} true strength", "defence 10% tighter", dict(focus_def=0.90)),
    ]
    rows = [dict(assumption="BASE CASE", scenario="as modelled", p_top=pt, p_rel=pr, mean_pos=base["mean_pos"], mean_pts=base["mean_pts"])]
    for grp, label, kw in scen:
        kws = {**base_kw, **kw}
        if grp.endswith("true strength") and kw.get("focus_def") is not None and "focus_att" not in kw: pass
        fa, fd = kws.pop("focus_att", 1.0), kws.pop("focus_def", 1.0)
        if kws["half_life_days"] and played.date.isna().any(): continue
        r = run_scenario(played, rem, teams, fi, U, tb, args.topn, args.rel, focus_att=fa, focus_def=fd, **kws)
        rows.append(dict(assumption=grp, scenario=label, p_top=r["p_top"], p_rel=r["p_rel"], mean_pos=r["mean_pos"], mean_pts=r["mean_pts"]))
    sens = pd.DataFrame(rows); sens["delta_p_top"] = sens.p_top - pt
    sens.to_csv(f"{args.outdir}/sensitivity_results.csv", index=False)
    swing = (sens[sens.assumption != "BASE CASE"].groupby("assumption").p_top.agg(lambda s: s.max() - s.min())
             .sort_values(ascending=False).rename("swing_in_p_top").to_frame())
    swing["low"] = sens[sens.assumption != "BASE CASE"].groupby("assumption").p_top.min()
    swing["high"] = sens[sens.assumption != "BASE CASE"].groupby("assumption").p_top.max()
    swing.to_csv(f"{args.outdir}/sensitivity_ranking.csv")
    top3 = list(swing.index[:3]); summary["top3_sensitive_assumptions"] = top3
    print("\nSensitivity of P(top %d) (base %.3f):" % (args.topn, pt)); print(sens.round(4).to_string(index=False))
    print("\nRanked by swing:"); print(swing.round(4).to_string()); print("\nThree most influential assumptions:", top3)
    fig, ax = plt.subplots(figsize=(9, 4.6))
    sw = swing.iloc[::-1]
    ax.barh(sw.index, (sw.high - sw.low) * 100, left=sw.low * 100, color="#1F3864")
    ax.axvline(pt * 100, color="#C62828", ls="--", label=f"Base case {pt:.1%}"); ax.legend(frameon=False)
    ax.set_xlabel(f"P(top {args.topn}) (%) range across tested values"); ax.set_title("Sensitivity: which assumptions move the answer most", loc="left", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig(f"{args.outdir}/sensitivity.png", dpi=200); plt.close(fig)

    with open(f"{args.outdir}/summary.json", "w") as f: json.dump(summary, f, indent=2, default=float)
    print(f"\nAll outputs written to ./{args.outdir}/")

if __name__ == "__main__":
    main()
