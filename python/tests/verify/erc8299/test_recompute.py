import json
from pathlib import Path

import pytest

from agent_sdk.verify.erc8299.recompute import (
    compute_commitment_hash,
    compute_raw_input_hash,
    compute_sanitization_pipeline_hash,
)

# ── Inline golden vectors (primary) ──────────────────────────────────────
# These reproduce the vectors from recompute-kit/conformance/agent-flow.vectors.json
# for steps "wyriwe/raw" and "wyriwe/pipeline". They are duplicated here so
# tests pass even when recompute-kit is not present on disk.

RAW_INLINE_VECTORS = [
    {
        "id": "wyriwe-raw",
        "label": "raw_input_hash = keccak256(raw_user_input) for 'hello'",
        "inputs": {"raw_input_hex": "0x68656c6c6f"},
        "expected": "0x1c8aff950685c2ed4bc3174f3472287b56d9517b9c948127319a09a7a36deac8",
    },
    {
        "id": "wyriwe-raw-case1",
        "label": "raw_input_hash for ERC-8299 Case 1",
        "inputs": {"raw_input_hex": "0x7472616e7366657220312045544820746f203078414243442e2e2e"},
        "expected": "0x49a368dd77974bb589199333d0ee5e6796c1ae449b13b5336bdb5a3606ac4772",
    },
    {
        "id": "wyriwe-raw-case2",
        "label": "raw_input_hash for ERC-8299 Case 2",
        "inputs": {
            "raw_input_hex": "0x7472616e7366657220312045544820746f203078414243442e2e2e203c7363726970743e616c6572742831293c2f7363726970743e"
        },
        "expected": "0xf941af070de0f3096ac705c8be1489658487bbd18d2a96ddab70e4a87a3a5e54",
    },
]

PIPELINE_INLINE_VECTORS = [
    {
        "id": "wyriwe-pipeline",
        "label": "sanitization_pipeline_hash = keccak256(utf8(cid) || raw_input_hash)",
        "inputs": {
            "spec_cid": "ipfs://QmccvoM6aRVgZ2dtFWvT6Wm3DmTvoAUHHotK7uQufnStVR",
            "raw_input_hash": "0x1c8aff950685c2ed4bc3174f3472287b56d9517b9c948127319a09a7a36deac8",
        },
        "expected": "0x5798efed4aa92f96a0622fc30268042b067294bdb5fd06f599bf8d84fd5d734b",
    },
    {
        "id": "wyriwe-pipeline-case1",
        "label": "sanitization_pipeline_hash for ERC-8299 Case 1 (identity sentinel URI)",
        "inputs": {
            "spec_cid": "ipfs://Qmccvom6aRVgZ2dtFWvT6Wm3DmTvoAUHHotK7uQufnStVR",
            "raw_input_hash": "0x49a368dd77974bb589199333d0ee5e6796c1ae449b13b5336bdb5a3606ac4772",
        },
        "expected": "0x0bac6c485a2b53c833d464e1b41ff387363d1a529026984d7aff276cd1adec38",
    },
    {
        "id": "wyriwe-pipeline-case2",
        "label": "sanitization_pipeline_hash for ERC-8299 Case 2",
        "inputs": {
            "spec_cid": "ipfs://bafkreigh2akiscaildcqabsyg3dfr6chu3fgpregiymsck7e7aqa4s52zy",
            "raw_input_hash": "0xf941af070de0f3096ac705c8be1489658487bbd18d2a96ddab70e4a87a3a5e54",
        },
        "expected": "0x6650cdd004e5a9a968838cb46a719130742b804a48a5bf36bfab815ee47ae5c6",
    },
]

COMMITMENT_INLINE_VECTORS = [
    {
        "id": "wyriwe-commitment-case1",
        "label": "commitmentHash for ERC-8299 Case 1 and Case 3 values",
        "inputs": {
            "agent_id": "0x000000000000000000000000000000000000000000000000000000000000035c",
            "model_hash": "0x8209ab3880d92d34ec49492cc29881fc0f84320585c8ca989730764b5d5c9ce8",
            "input_hash": "0x49a368dd77974bb589199333d0ee5e6796c1ae449b13b5336bdb5a3606ac4772",
            "output_hash": "0xb244ca6861bb4505ea20daa57aa4e8c20e9da91728f2874458b1eb979de693f3",
            "timestamp": 1790000000,
        },
        "expected": "0xea3f7e0187df96ebedda5760f1abc6cbe1d2ed58753a6a4ed8035d7458d0c437",
    },
]


def _conformance_vectors(step):
    """Read repo-local testkit golden vectors for the given step.

    Returns an empty list if the file is not present (the inline vectors
    are the primary assertion; the file-based check is a secondary
    cross-check).
    """
    vectors_path = (
        Path(__file__).resolve().parents[4]
        / "testkit"
        / "vectors"
        / "erc8299-wyriwe.vectors.json"
    )
    if not vectors_path.exists():
        return []
    with open(vectors_path) as f:
        data = json.load(f)
    return [v for v in data["vectors"] if v["step"] == step]


class TestComputeRawInputHash:
    """ERC-8299 Section 45: raw_input_hash = keccak256(raw_user_input)."""

    @pytest.mark.parametrize(
        "vec",
        RAW_INLINE_VECTORS,
        ids=[v["id"] for v in RAW_INLINE_VECTORS],
    )
    def test_inline_golden_vectors(self, vec):
        assert compute_raw_input_hash(vec["inputs"]["raw_input_hex"]) == vec["expected"]

    def test_conformance_vectors_from_file(self):
        file_vectors = _conformance_vectors("wyriwe/raw")
        if not file_vectors:
            pytest.skip("testkit vectors not found — skipping file-based conformance check")

        for vec in file_vectors:
            label = f"{vec['id']}: {vec.get('desc', vec.get('spec', '(no description)'))}"
            assert compute_raw_input_hash(vec["inputs"]["raw_input_hex"]) == vec["expected"], label

    def test_empty_input(self):
        """Empty hex input has known keccak256 digest."""
        result = compute_raw_input_hash("0x")
        assert result == "0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470"

    def test_single_byte(self):
        """Single byte input produces a valid hash distinct from empty input."""
        result = compute_raw_input_hash("0x00")
        assert result != compute_raw_input_hash("0x")
        assert result.startswith("0x")
        assert len(result) == 66


class TestComputeCommitmentHash:
    """ERC-8299 Section 3: commitmentHash = keccak256(abi.encode(agentId, modelHash, inputHash, outputHash, timestamp))."""

    @pytest.mark.parametrize(
        "vec",
        COMMITMENT_INLINE_VECTORS,
        ids=[v["id"] for v in COMMITMENT_INLINE_VECTORS],
    )
    def test_inline_golden_vectors(self, vec):
        v = vec["inputs"]
        assert (
            compute_commitment_hash(
                v["agent_id"], v["model_hash"], v["input_hash"], v["output_hash"], v["timestamp"]
            )
            == vec["expected"]
        )

    def test_conformance_vectors_from_file(self):
        file_vectors = _conformance_vectors("wyriwe/commitment")
        if not file_vectors:
            pytest.skip("testkit vectors not found — skipping file-based conformance check")

        for vec in file_vectors:
            v = vec["inputs"]
            label = f"{vec['id']}: {vec.get('desc', vec.get('spec', '(no description)'))}"
            assert (
                compute_commitment_hash(
                    v["agent_id"], v["model_hash"], v["input_hash"], v["output_hash"], v["timestamp"]
                )
                == vec["expected"]
            ), label

    def test_timestamp_changes_the_hash(self):
        v = COMMITMENT_INLINE_VECTORS[0]["inputs"]
        other = compute_commitment_hash(
            v["agent_id"], v["model_hash"], v["input_hash"], v["output_hash"], v["timestamp"] + 1
        )
        assert other != COMMITMENT_INLINE_VECTORS[0]["expected"]


class TestComputeSanitizationPipelineHash:
    """ERC-8299 Section 46: sanitization_pipeline_hash = keccak256(utf8(cid) || raw_input_hash)."""

    @pytest.mark.parametrize(
        "vec",
        PIPELINE_INLINE_VECTORS,
        ids=[v["id"] for v in PIPELINE_INLINE_VECTORS],
    )
    def test_inline_golden_vectors(self, vec):
        assert (
            compute_sanitization_pipeline_hash(
                vec["inputs"]["spec_cid"], vec["inputs"]["raw_input_hash"]
            )
            == vec["expected"]
        )

    def test_conformance_vectors_from_file(self):
        file_vectors = _conformance_vectors("wyriwe/pipeline")
        if not file_vectors:
            pytest.skip("testkit vectors not found — skipping file-based conformance check")

        for vec in file_vectors:
            label = f"{vec['id']}: {vec.get('desc', vec.get('spec', '(no description)'))}"
            assert (
                compute_sanitization_pipeline_hash(
                    vec["inputs"]["spec_cid"], vec["inputs"]["raw_input_hash"]
                )
                == vec["expected"]
            ), label

    def test_empty_cid(self):
        """Empty CID produces a valid hash."""
        raw_hash = "0x1c8aff950685c2ed4bc3174f3472287b56d9517b9c948127319a09a7a36deac8"
        result = compute_sanitization_pipeline_hash("", raw_hash)
        assert result.startswith("0x")
        assert len(result) == 66

    def test_different_cids_different_hashes(self):
        """Different CIDs produce different pipeline hashes."""
        raw_hash = "0x1c8aff950685c2ed4bc3174f3472287b56d9517b9c948127319a09a7a36deac8"
        result1 = compute_sanitization_pipeline_hash("cid:a", raw_hash)
        result2 = compute_sanitization_pipeline_hash("cid:b", raw_hash)
        assert result1 != result2
