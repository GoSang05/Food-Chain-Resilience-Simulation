"""Publication exports; labels use English to avoid missing Korean fonts."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
from scipy.stats import t as student_t


def save(fig, directory: Path, name: str) -> None:
    fig.tight_layout()
    for suffix in ("png", "svg"):
        fig.savefig(directory / f"{name}.{suffix}", dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_figures(out: Path, results: pd.DataFrame, baselines: pd.DataFrame) -> None:
    figures = out / "figures"
    figures.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    # Network drawings remain useful even when a baseline was rejected.
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, kind in zip(axes, ["chain", "dense"]):
        paths = sorted((out / "models").glob(f"{kind}-*-balanced.npz"))
        if not paths:
            ax.text(.5, .5, "No candidate available", ha="center")
            continue
        a = np.load(paths[0])["adjacency"]
        g = nx.from_numpy_array(a.T, create_using=nx.DiGraph)
        nx.draw_networkx(g, pos=nx.circular_layout(g), ax=ax, node_color="#a8d5ba", arrowsize=20,
                         labels={i: f"S{i}" for i in g})
        ax.set_title(f"{kind}: S={len(a)}, L={int(a.sum())}, C={a.mean():.3f}")
        ax.set_xlabel("Prey → consumer (layout has no spatial units)")
    save(fig, figures, "01_networks")
    if results.empty:
        return
    selected = results[(results.experiment == "C") & (results.role == "producer")]
    if selected.empty:
        selected = results
    selected = selected[selected.disturbance == selected.disturbance.max()].iloc[0]
    tr = np.load(out / "trajectories" / f"{selected.trial_id}.npz")
    burn = np.load(out / "trajectories" / f"{selected.baseline_id}-burn.npz")
    b, c, time = tr["biomass"], tr["control"], tr["time"]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for i in range(b.shape[1]):
        line, = ax.plot(time, b[:, i], label=f"S{i} disturbed")
        ax.plot(time, c[:, i], "--", color=line.get_color(), alpha=.6, label=f"S{i} control")
        tail = burn["time"] >= burn["time"][-1] - 100
        ax.plot(burn["time"][tail] - burn["time"][-1], burn["biomass"][tail, i], color=line.get_color())
    ax.axvline(0, color="black", linestyle=":", label="Pulse")
    ax.set(xlabel="Time relative to pulse (model time units)", ylabel="Biomass (model biomass units)",
           title=f"{selected.kind}, {selected.role}, reduction={selected.disturbance:.0%}")
    ax.legend(ncol=3, fontsize=8)
    save(fig, figures, "02_biomass_timeseries")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    x = np.arange(b.shape[1]); width = .25
    for shift, values, label in [(-width, c[0], "Pre-pulse"), (0, b[-1], "Disturbed final"), (width, c[-1], "Control final")]:
        axes[0].bar(x + shift, values, width, label=label)
    axes[0].set(xticks=x, xticklabels=[f"S{i}" for i in x], xlabel="Species", ylabel="Biomass (model units)")
    axes[0].legend(fontsize=8)
    axes[1].plot(time, b.sum(1), label="Disturbed total")
    axes[1].plot(time, c.sum(1), "--", label="Control total")
    axes[1].set(xlabel="Time after pulse (model units)", ylabel="Total biomass (model units)")
    axes[1].legend()
    save(fig, figures, "03_before_after")
    a = results[results.experiment == "A"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for strength, frame in a.groupby("disturbance"):
        group_plot(axes[0], frame, "links", "recovery_time", f"{strength:.0%} reduction")
        group_plot(axes[1], frame, "links", "recovered", f"{strength:.0%} reduction")
    axes[0].set(xlabel="Feeding links L (count)", ylabel="Recovery time, recovered trials only (time units)")
    axes[1].set(xlabel="Feeding links L (count)", ylabel="Recovered fraction (unitless)", ylim=(-.05, 1.05))
    for ax in axes: ax.legend(fontsize=8)
    save(fig, figures, "04_links_recovery")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for mode, frame in results[results.experiment == "B"].groupby("mode"):
        group_plot(axes[0], frame, "disturbance", "recovery_time", mode)
        vals = []
        for ident in frame.baseline_id.unique():
            m = np.load(out / "models" / f"{ident}.npz")
            vals.extend(m["weights"][m["weights"] > 0])
        axes[1].hist(vals, bins=np.linspace(0, 1, 11), alpha=.5, label=mode)
    axes[0].set(xlabel="Biomass removal fraction (unitless)", ylabel="Recovery time, recovered trials only (time units)")
    axes[1].set(xlabel="Diet preference weight (unitless)", ylabel="Feeding links across accepted replicates (count)")
    for ax in axes: ax.legend(fontsize=8)
    save(fig, figures, "05_preferences_recovery")
    fig, ax = plt.subplots(figsize=(7, 4))
    for strength, frame in a.groupby("disturbance"):
        group_plot(ax, frame, "connectance", "secondary_extinction_fraction", f"{strength:.0%} reduction")
    ax.set(xlabel="Connectance C = L / S² (unitless)", ylabel="Additional non-target extinction fraction (unitless)")
    ax.legend()
    save(fig, figures, "06_complexity_extinctions")
    fig, ax = plt.subplots(figsize=(8, 4))
    for role, frame in results[results.experiment == "C"].groupby("role"):
        group_plot(ax, frame, "disturbance", "recovery_time", role)
    ax.set(xlabel="Biomass removal fraction (unitless)", ylabel="Recovery time, recovered trials only (time units)")
    ax.legend()
    save(fig, figures, "07_target_roles")
    if (out / 'interactions.csv').exists():
        interactions = pd.read_csv(out / 'interactions.csv')
        fig, axes = plt.subplots(1, 2, figsize=(11, 4))
        for kind in ['chain', 'sparse', 'medium', 'dense']:
            ids = baselines[(baselines.kind == kind) & (baselines['mode'] == 'balanced')].baseline_id
            frame = interactions[interactions.baseline_id.isin(ids)]
            off = frame[frame.consumer_or_row != frame.prey_or_column]
            axes[0].hist(off.jacobian_entry, bins=20, histtype='step', label=kind)
            axes[1].hist(frame.loc[frame.diet_weight > 0, 'feeding_flux'], bins=15, histtype='step', label=kind)
        axes[0].set(xlabel='Off-diagonal community Jacobian entry (1/time unit)', ylabel='Matrix entries (count)')
        axes[1].set(xlabel='Baseline feeding flux Q (biomass/time units)', ylabel='Feeding links (count)')
        for ax in axes: ax.legend(fontsize=8)
        save(fig, figures, '08_realized_interactions')


def group_plot(ax, frame: pd.DataFrame, x: str, y: str, label: str) -> None:
    xs, means, widths = [], [], []
    for value, group in frame.groupby(x):
        data = group[y].dropna().astype(float).to_numpy()
        xs.append(value)
        means.append(data.mean() if len(data) else np.nan)
        widths.append(student_t.ppf(.975, len(data) - 1) * data.std(ddof=1) / np.sqrt(len(data)) if len(data) > 1 else np.nan)
    if y == 'recovery_time' and not np.isfinite(means).any() and not getattr(ax, '_no_recovery_label', False):
        ax.text(.5, .5, 'No recovery observed in these groups', transform=ax.transAxes, ha='center', fontsize=9)
        ax._no_recovery_label = True
    ax.errorbar(xs, means, yerr=widths, marker="o", capsize=3, label=label)


def write_report(out: Path, results: pd.DataFrame, baselines: pd.DataFrame) -> None:
    accepted = int(baselines.accepted.fillna(False).sum())
    text = ["# 실행 결과와 해석", "", f"공존/준정상성 기준 통과: {accepted}/{len(baselines)} 후보 조건.",
            "탈락 조건은 baselines.csv에 보존했다. 결과는 통과 조건에 한정되므로 선택 편향이 있다.", ""]
    if not results.empty:
        unique = results.drop_duplicates("trial_id")
        text += [f"서로 다른 교란 실행 {len(unique)}개; A/B/C 분석 행 {len(results)}개(일부 동일 실행 재사용).",
                 f"회복 판정 {int(unique.recovered.sum())}/{len(unique)}, 추가 비대상 멸종 합계 {int(unique.secondary_extinctions.sum())}건.",
                 "", "| 실험 A 조건 | 통과 교란 수 | 회복 수 | 회복한 경우 평균 시간 | 추가 비대상 멸종 합계 |", "|---|---:|---:|---:|---:|"]
        for kind, group in results[results.experiment == "A"].groupby("kind", sort=False):
            text.append(f"| {kind} | {len(group)} | {int(group.recovered.sum())} | {group.recovery_time.mean():.2f} | {int(group.secondary_extinctions.sum())} |")
        text += ["", "평균 회복 시간은 미회복 실험을 제외한 조건부 평균이다. 반드시 회복 비율과 함께 읽는다.",
                 "서로 다른 교란 강도를 합친 표는 기술 요약이며 유의성 검정이 아니다. 조건별 평균·95% t 구간은 summary.csv에 있다.",
                 "회복시간이 짧으면 이 모델의 유한 교란 후 복귀가 빠르다는 뜻이며 실제 생태계의 보편 법칙을 입증하지 않는다.",
                 "추가 멸종이 0이면 이 조건·관측 기간에서 연쇄 멸종을 관찰하지 못했다는 뜻이다. 구조적 강건성의 증거로 확대할 수 없다.",
                 "동일 반복 번호의 A 조건은 종별 체질량·생리 매개변수를 고정한다. 연결 추가로 영양단계와 먹이 경로가 함께 바뀌므로 구조 효과와 연결 수 효과를 완전히 분리하지는 못한다.",
                 "실험 B는 구조와 생리 매개변수를 고정하지만 선호 가중치 변경 후 기준 상태를 다시 만든다. 서로 다른 기준 상태의 생물량도 결과에 관여한다.",
                 "실험 C는 같은 기준 상태에서 역할별로 비교한다. 가장 낮은 인덱스 또는 중간 영양단계에 가까운 대표 종을 사용한다."]
    else:
        text += ["공존 기준을 통과한 실험이 없어 교란 회복에 관한 결론을 낼 수 없다."]
    text += ["", "수치오차 민감도는 numerical_checks.csv 참조. 실패 시 결과를 발표용 확정 결과로 쓰지 않는다.",
             "주기 궤도는 위상 차이 때문에 대조군 궤도로 복귀하지 않을 수 있다. 비평형 기준 상태의 Jacobian 고유값은 보고하지 않는다.",
             "원논문 전체 재현이 아니다. 문헌 확인 범위, 자기제한 가정, 작은 종 수 등의 한계는 docs/model.md와 docs/literature.md 참조."]
    (out / "report.md").write_text("\n".join(text) + "\n")
