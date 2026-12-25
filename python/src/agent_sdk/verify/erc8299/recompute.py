from eth_abi import encode
from eth_hash.auto import keccak
from eth_utils import to_bytes, to_hex


def compute_raw_input_hash(raw_input_hex: str) -> str:
    """
    Compute the raw input hash for a WYRIWE attestation.

    ERC-8299 Section 45: raw_input_hash = keccak256(raw_user_input).

    Args:
        raw_input_hex: The raw user input as a 0x-prefixed hex string.

    Returns:
        The 32-byte keccak256 hash of the raw input, 0x-prefixed.
    """
    raw_bytes = to_bytes(hexstr=raw_input_hex)
    return to_hex(keccak(raw_bytes))


def compute_sanitization_pipeline_hash(spec_cid: str, raw_input_hash: str) -> str:
    """
    Compute the sanitization pipeline hash for a WYRIWE attestation.

    ERC-8299 Section 46: sanitization_pipeline_hash =
        keccak256(utf8(sanitization_spec_uri) || raw_input_hash).

    The spec_cid argument is the full sanitization spec URI, including the
    ipfs:// prefix, which is part of the preimage. It is converted to UTF-8
    bytes, then concatenated with the raw_input_hash bytes before hashing.
    The parameter name is kept for compatibility.

    Args:
        spec_cid: The sanitization spec URI, e.g. "ipfs://Qm...".
        raw_input_hash: The raw input hash (32 bytes, 0x-prefixed).

    Returns:
        The 32-byte keccak256 hash of the concatenated bytes, 0x-prefixed.
    """
    cid_bytes = spec_cid.encode("utf-8")
    raw_bytes = to_bytes(hexstr=raw_input_hash)
    return to_hex(keccak(cid_bytes + raw_bytes))


def compute_commitment_hash(
    agent_id: str, model_hash: str, input_hash: str, output_hash: str, timestamp: int
) -> str:
    """
    Compute the commitment hash for a WYRIWE attestation.

    ERC-8299 Section 3 and verification check 2:
        commitmentHash = keccak256(abi.encode(agentId, modelHash, inputHash,
        outputHash, timestamp)), with the five values encoded as
        bytes32, bytes32, bytes32, bytes32, uint256.

    Args:
        agent_id: The ERC-8004 agent identity anchor, 32 bytes, 0x-prefixed.
        model_hash: The model commitment, 32 bytes, 0x-prefixed.
        input_hash: The model input hash, 32 bytes, 0x-prefixed.
        output_hash: The model output hash, 32 bytes, 0x-prefixed.
        timestamp: Unix seconds at which the attestation was signed.

    Returns:
        The 32-byte keccak256 hash of the ABI-encoded values, 0x-prefixed.
    """
    encoded = encode(
        ["bytes32", "bytes32", "bytes32", "bytes32", "uint256"],
        [
            to_bytes(hexstr=agent_id),
            to_bytes(hexstr=model_hash),
            to_bytes(hexstr=input_hash),
            to_bytes(hexstr=output_hash),
            timestamp,
        ],
    )
    return to_hex(keccak(encoded))
