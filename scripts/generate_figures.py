#!/usr/bin/env python3
"""Generate publication-quality figures for Chapter 12 and synthesis sections."""

from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

OUT_DIR = Path(__file__).resolve().parent.parent / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.5,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})


def make_latency_throughput_map() -> None:
    fig, ax = plt.subplots(figsize=(9.2, 5.6))

    # Regimes: (label, latency_us, throughput_msgs_s, category, text_x, text_y, ha)
    points = [
        ("iceoryx2 / Ach (SHM)", 12, 1.2e6, "SHM / Kernel Bypass", 5.2, 4.2e5, "left"),
        ("Aeron (UDP/IPC)", 30, 5.0e6, "Brokerless RT", 75, 6.0e6, "left"),
        ("EtherCAT (L2 Frame)", 80, 1.0e4, "Fieldbus / TSN", 8, 2.2e3, "left"),
        ("CAN-FD / CANopen", 450, 3.5e3, "Fieldbus / TSN", 700, 6.0e2, "left"),
        ("DDS / RTPS (UDP LAN)", 220, 2.0e5, "Brokerless RT", 180, 2.6e6, "right"),
        ("Eclipse Zenoh", 280, 1.5e5, "Brokerless RT", 750, 2.2e5, "left"),
        ("LCM (UDP Multicast)", 320, 6.0e4, "Brokerless RT", 12, 2.6e4, "left"),
        ("NATS Core", 500, 6.0e5, "Enterprise / RPC", 1.5e3, 1.6e6, "left"),
        ("gRPC (HTTP/2 LAN)", 2200, 9.0e4, "Enterprise / RPC", 5e3, 9.0e4, "left"),
        ("Apache Kafka (Batched)", 5500, 1.1e6, "Enterprise / RPC", 1.8e4, 2.2e6, "left"),
        ("RabbitMQ + Celery", 18000, 2.0e4, "Enterprise / RPC", 5e4, 2.0e4, "left"),
        ("MQTT 5.0 / CoAP (LAN)", 12000, 4.0e3, "IoT / Sensor Net", 3e4, 2.5e3, "left"),
        ("LoRaWAN (Sub-GHz)", 1.5e6, 0.08, "IoT / Sensor Net", 7.0e4, 0.9, "left"),
        ("JANUS / DCCL (Acoustic)", 4.5e6, 0.25, "Extreme Link", 1.2e7, 1.2, "left"),
        ("DTN BPv7 (Deep Space)", 1.2e9, 0.04, "Extreme Link", 1.5e7, 0.09, "left"),
    ]

    palette = {
        "SHM / Kernel Bypass": ("#0072B2", "D"),
        "Fieldbus / TSN": ("#D55E00", "s"),
        "Brokerless RT": ("#009E73", "o"),
        "Enterprise / RPC": ("#CC79A7", "^"),
        "IoT / Sensor Net": ("#E69F00", "v"),
        "Extreme Link": ("#56B4E9", "P"),
    }

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(4, 6e9)
    ax.set_ylim(1e-2, 2.5e7)

    plotted_cats = set()
    for name, lat, thr, cat, tx, ty, ha in points:
        color, marker = palette[cat]
        lbl = cat if cat not in plotted_cats else None
        plotted_cats.add(cat)
        ax.scatter(lat, thr, color=color, marker=marker, s=78, edgecolor="black", linewidth=0.7, zorder=4, label=lbl)
        ax.annotate(
            name,
            xy=(lat, thr),
            xytext=(tx, ty),
            textcoords="data",
            ha=ha,
            va="center",
            fontsize=8.2,
            color="#1a1a1a",
            arrowprops={"arrowstyle": "-", "color": "#777777", "lw": 0.8, "shrinkA": 2, "shrinkB": 5},
            zorder=5,
        )

    xticks = [10, 100, 1e3, 1e4, 1e5, 1e6, 1e7, 1e8, 1e9]
    xlabels = [r"$10\,\mu\mathrm{s}$", r"$100\,\mu\mathrm{s}$", "1 ms", "10 ms", "100 ms", "1 s", "10 s", "100 s", "1000 s"]
    ax.set_xticks(xticks)
    ax.set_xticklabels(xlabels)
    ax.set_xlabel("Typical One-Way Delivery Latency (p99 Operating Regime, Log Scale)")
    ax.set_ylabel("Typical Sustainable Message Rate (msgs/s, Log Scale)")
    ax.set_title("Protocol Operating Regimes: Latency vs. Message Rate\n(Illustrative Engineering Ranges Across Hardware & Link Media)")
    ax.grid(True, which="major", linestyle="--", linewidth=0.5, alpha=0.55)
    ax.legend(loc="lower left", frameon=True, framealpha=0.95, fontsize=8.5, ncol=2)

    fig.savefig(OUT_DIR / "latency_throughput_map.png")
    plt.close(fig)


def make_discovery_scaling_overhead() -> None:
    fig, ax = plt.subplots(figsize=(8.8, 4.9))
    n = np.linspace(5, 200, 200)
    endpoints_per_node = 20

    # Analytic endpoint-metadata records exchanged on startup:
    # Full-mesh SEDP: N*(N-1)*E total directed metadata transfers
    # Discovery Server / Zenoh Router: 2*N*E registration + lookup transfers (sparse graph)
    sedp_msgs = n * (n - 1) * endpoints_per_node
    server_msgs = 2 * n * endpoints_per_node

    ax.set_yscale("log")
    ax.plot(n, sedp_msgs, color="#D55E00", linewidth=2.5, label=r"Peer-to-Peer SEDP Mesh: $M(N) = N(N-1)E$")
    ax.plot(n, server_msgs, color="#0072B2", linewidth=2.5, linestyle="--", label=r"Sparse-Matching Discovery Server / Router: $M(N) = 2NE$")

    ax.fill_between(n, server_msgs, sedp_msgs, color="#D55E00", alpha=0.09)
    ax.axhline(50000, color="#666666", linestyle=":", linewidth=1.1)
    ax.text(196, 62000, "Large-Cluster SEDP Burst Threshold (50k Startup Records)", fontsize=8.3, color="#444444", ha="right")

    for target_n, offset in [(50, (-8, 22)), (150, (-12, 20))]:
        y_p2p = target_n * (target_n - 1) * endpoints_per_node
        y_srv = 2 * target_n * endpoints_per_node
        ax.scatter([target_n, target_n], [y_p2p, y_srv], color=["#D55E00", "#0072B2"], zorder=5, s=45)
        ax.annotate(
            f"N={target_n}: {y_p2p:,.0f} vs {y_srv:,.0f}",
            xy=(target_n, y_p2p),
            xytext=offset,
            textcoords="offset points",
            ha="center",
            fontsize=8.5,
            fontweight="bold",
            color="#A04000",
            arrowprops={"arrowstyle": "-", "color": "#A04000", "lw": 0.8},
        )

    ax.set_xlim(5, 200)
    ax.set_ylim(100, 1.5e6)
    ax.set_xlabel("Number of Participating Nodes (N), Assuming E = 20 Endpoints per Node")
    ax.set_ylabel("Startup Endpoint Metadata Records (Log Scale)")
    ax.set_title("Analytic Discovery Control-Plane Scaling Model\nPeer-to-Peer SEDP Mesh vs. Centralized/Routed Discovery")
    ax.grid(True, which="both", linestyle="--", linewidth=0.45, alpha=0.5)
    ax.legend(loc="lower right", frameon=True, framealpha=0.95, fontsize=9)

    fig.savefig(OUT_DIR / "discovery_scaling_overhead.png")
    plt.close(fig)


def make_protocol_profile_heatmap() -> None:
    protocols = [
        "iceoryx2 (SHM)",
        "EtherCAT (L2)",
        "CAN-FD / CANopen",
        "OMG DDS / RTPS",
        "ROS 2 (rmw_dds)",
        "Eclipse Zenoh",
        "LCM / ZeroMQ",
        "gRPC / Arrow Flight",
        "RabbitMQ + Celery",
        "Apache Kafka",
        "MQTT 5.0 / CoAP",
        "DTN BPv7 + DCCL",
    ]
    groups = [
        "A: Latency &\nDeterminism",
        "B: Throughput\n& Footprint",
        "C: Delivery &\nState",
        "D: Discovery &\nScaling",
        "E: Link & WAN\nResilience",
        "F: Typing &\nZero-Copy",
        "G: QoS & Flow\nControl",
        "H: Security &\nSafety",
        "I: Observability\n& Replay",
        "J: Ecosystem &\nPortability",
    ]

    # Qualitative 1-5 rubric scores derived from Part II-V specifications
    scores = np.array([
        [5, 5, 2, 2, 1, 5, 3, 3, 3, 3],  # iceoryx2
        [5, 3, 3, 2, 1, 3, 4, 3, 4, 5],  # EtherCAT
        [5, 2, 2, 2, 3, 3, 4, 3, 4, 5],  # CAN-FD / CANopen
        [4, 4, 4, 3, 3, 4, 5, 5, 4, 5],  # OMG DDS / RTPS
        [3, 4, 4, 3, 3, 4, 5, 4, 5, 5],  # ROS 2
        [4, 5, 4, 5, 5, 4, 4, 4, 4, 4],  # Zenoh
        [4, 5, 2, 3, 3, 3, 2, 2, 4, 4],  # LCM / ZeroMQ
        [2, 5, 3, 4, 4, 5, 3, 4, 5, 5],  # gRPC / Arrow Flight
        [1, 3, 4, 4, 4, 3, 4, 4, 4, 5],  # RabbitMQ + Celery
        [2, 5, 5, 4, 4, 4, 4, 4, 5, 5],  # Apache Kafka
        [2, 3, 3, 4, 5, 2, 3, 3, 3, 5],  # MQTT / CoAP
        [1, 1, 5, 3, 5, 4, 3, 4, 3, 4],  # DTN BPv7 + DCCL
    ])

    fig, ax = plt.subplots(figsize=(10.5, 6.2))
    cmap = plt.get_cmap("viridis")
    im = ax.imshow(scores, cmap=cmap, aspect="auto", vmin=1, vmax=5)

    ax.set_xticks(np.arange(len(groups)))
    ax.set_xticklabels(groups, rotation=28, ha="right", fontsize=8.8)
    ax.set_yticks(np.arange(len(protocols)))
    ax.set_yticklabels(protocols, fontsize=9.2)

    for i in range(len(protocols)):
        for j in range(len(groups)):
            val = scores[i, j]
            txt_color = "white" if val <= 3 else "#111111"
            ax.text(j, i, str(val), ha="center", va="center", color=txt_color, fontweight="bold", fontsize=9.5)

    cbar = fig.colorbar(im, ax=ax, shrink=0.85, pad=0.02)
    cbar.set_ticks([1, 2, 3, 4, 5])
    cbar.set_ticklabels(["1: Minimal", "2: Basic", "3: Moderate", "4: Strong", "5: Exemplary"])
    ax.set_title("Comparative Protocol Capability Matrix Across Evaluation Groups A–J\n(Qualitative 1–5 Engineering Rubric; Not an End-to-End Microbenchmark)")

    fig.savefig(OUT_DIR / "protocol_profile_heatmap.png")
    plt.close(fig)


if __name__ == "__main__":
    make_latency_throughput_map()
    make_discovery_scaling_overhead()
    make_protocol_profile_heatmap()
    print("Generated 3 figures cleanly in", OUT_DIR)
