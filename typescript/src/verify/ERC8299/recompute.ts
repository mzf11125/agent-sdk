import { concat, encodeAbiParameters, keccak256, stringToHex } from 'viem'

/**
 * Compute the raw input hash for a WYRIWE attestation.
 *
 * ERC-8299 Section 45: raw_input_hash = keccak256(raw_user_input).
 *
 * @param rawInputHex - The raw user input as a 0x-prefixed hex string.
 * @returns The 32-byte keccak256 hash of the raw input.
 */
export function computeRawInputHash(rawInputHex: `0x${string}`): `0x${string}` {
  return keccak256(rawInputHex)
}

/**
 * Compute the sanitization pipeline hash for a WYRIWE attestation.
 *
 * ERC-8299 Section 46: sanitization_pipeline_hash =
 *     keccak256(utf8(sanitization_spec_uri) || raw_input_hash).
 *
 * The specCid argument is the full URI, including the ipfs:// prefix, which is
 * part of the preimage. It is converted to UTF-8 bytes, then concatenated with the
 * raw_input_hash bytes before hashing.
 *
 * @param specCid - The sanitization spec URI, e.g. "ipfs://Qm..." (the name is kept for compatibility).
 * @param rawInputHash - The raw input hash (32 bytes, 0x-prefixed).
 * @returns The 32-byte keccak256 hash of the concatenated bytes.
 */
export function computeSanitizationPipelineHash(
  specCid: string,
  rawInputHash: `0x${string}`,
): `0x${string}` {
  const cidBytes = stringToHex(specCid)
  return keccak256(concat([cidBytes, rawInputHash]))
}

/**
 * Compute the commitment hash for a WYRIWE attestation.
 *
 * ERC-8299 Section 3 and verification check 2:
 *     commitmentHash = keccak256(abi.encode(agentId, modelHash, inputHash,
 *     outputHash, timestamp)), with the five values encoded as
 *     bytes32, bytes32, bytes32, bytes32, uint256.
 *
 * @returns The 32-byte keccak256 hash of the ABI-encoded values.
 */
export function computeCommitmentHash(
  agentId: `0x${string}`,
  modelHash: `0x${string}`,
  inputHash: `0x${string}`,
  outputHash: `0x${string}`,
  timestamp: bigint,
): `0x${string}` {
  return keccak256(
    encodeAbiParameters(
      [
        { type: 'bytes32' },
        { type: 'bytes32' },
        { type: 'bytes32' },
        { type: 'bytes32' },
        { type: 'uint256' },
      ],
      [agentId, modelHash, inputHash, outputHash, timestamp],
    ),
  )
}
