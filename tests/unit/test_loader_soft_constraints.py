"""Scenario loader: solver.hard_* controls tag-derived and default rule hardness."""

from pathlib import Path

import yaml

from proxlb_solver.loader import load_scenario


def _write_scenario(
    tmp_path: Path,
    hard_anti_affinity: bool = True,
    hard_affinity: bool = True,
) -> Path:
    data = {
        "name": "hard-tag-loader",
        "balancing": {"method": "memory", "balanciness": 5},
        "solver": {
            "hard_affinity": hard_affinity,
            "hard_anti_affinity": hard_anti_affinity,
        },
        "nodes": {
            "node-A": {"cpu_total": 10, "memory_total_gb": 64},
            "node-B": {"cpu_total": 10, "memory_total_gb": 64},
        },
        "vms": {
            "vm-1": {
                "node": "node-A",
                "cpu": 1,
                "memory_gb": 4,
                "tags": ["plb_anti_affinity_db", "plb_affinity_web"],
            },
            "vm-2": {
                "node": "node-B",
                "cpu": 1,
                "memory_gb": 4,
                "tags": ["plb_anti_affinity_db", "plb_affinity_web"],
            },
        },
        "constraints": {
            "anti_affinity": [
                {"name": "explicit-hard-aa", "vms": ["vm-1", "vm-2"], "hard": True},
            ],
        },
        "expect": {"feasible": True},
    }
    path = tmp_path / "scenario.yaml"
    path.write_text(yaml.dump(data))
    return path


def test_tag_anti_affinity_hard_by_default(tmp_path: Path) -> None:
    cluster = load_scenario(_write_scenario(tmp_path))
    aa = {r["name"]: r for r in cluster.constraints.anti_affinity}
    assert aa["plb_anti_affinity_db"]["hard"] is True
    assert aa["explicit-hard-aa"]["hard"] is True


def test_hard_anti_affinity_false_softens_tags_not_explicit(tmp_path: Path) -> None:
    cluster = load_scenario(_write_scenario(tmp_path, hard_anti_affinity=False))
    aa = {r["name"]: r for r in cluster.constraints.anti_affinity}
    assert aa["plb_anti_affinity_db"]["hard"] is False
    assert aa["explicit-hard-aa"]["hard"] is True


def test_hard_affinity_false_softens_tag_affinity(tmp_path: Path) -> None:
    cluster = load_scenario(_write_scenario(tmp_path, hard_affinity=False))
    aff = {r["name"]: r for r in cluster.constraints.affinity}
    assert aff["plb_affinity_web"]["hard"] is False


def test_hard_anti_affinity_false_softens_explicit_pve_without_hard(tmp_path: Path) -> None:
    data = {
        "name": "hard-pve-loader",
        "balancing": {"method": "memory", "balanciness": 5},
        "solver": {"hard_anti_affinity": False},
        "nodes": {
            "node-A": {"cpu_total": 10, "memory_total_gb": 64},
            "node-B": {"cpu_total": 10, "memory_total_gb": 64},
        },
        "vms": {
            "vm-1": {"node": "node-A", "cpu": 1, "memory_gb": 4},
            "vm-2": {"node": "node-B", "cpu": 1, "memory_gb": 4},
        },
        "constraints": {
            "anti_affinity": [
                {"name": "ha-aa", "vms": ["vm-1", "vm-2"], "origin": "pve"},
                {"name": "keep-hard", "vms": ["vm-1", "vm-2"], "origin": "pve", "hard": True},
            ],
        },
        "expect": {"feasible": True},
    }
    path = tmp_path / "pve-scenario.yaml"
    path.write_text(yaml.dump(data))
    cluster = load_scenario(path)
    aa = {r["name"]: r for r in cluster.constraints.anti_affinity}
    assert aa["ha-aa"]["hard"] is False
    assert aa["keep-hard"]["hard"] is True
