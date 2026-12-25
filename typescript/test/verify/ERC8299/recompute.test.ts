import { describe, expect, it } from 'vitest'
import { readFileSync, existsSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  computeCommitmentHash,
  computeRawInputHash,
  computeSanitizationPipelineHash,
} from '../../../src/verify/ERC8299/recompute.js'

// ── Inline golden vectors (primary) ──────────────────────────────────────
// These reproduce the vectors from testkit/vectors/erc8299-wyriwe.vectors.json
// for steps "wyriwe/raw" and "wyriwe/pipeline". They are duplicated here so
// tests pass even when the vectors file is not present on disk.

const RAW_VECTORS = [
  {
    id: 'wyriwe-raw',
    label: 'raw_input_hash = keccak256(raw_user_input) for "hello"',
    inputs: { raw_input_hex: '0x68656c6c6f' as const },
    expected: '0x1c8aff950685c2ed4bc3174f3472287b56d9517b9c948127319a09a7a36deac8' as const,
  },
  {
    id: 'wyriwe-raw-case1',
    label: 'raw_input_hash for ERC-8299 Case 1',
    inputs: { raw_input_hex: '0x7472616e7366657220312045544820746f203078414243442e2e2e' as const },
    expected: '0x49a368dd77974bb589199333d0ee5e6796c1ae449b13b5336bdb5a3606ac4772' as const,
  },
  {
    id: 'wyriwe-raw-case2',
    label: 'raw_input_hash for ERC-8299 Case 2',
    inputs: {
      raw_input_hex:
        '0x7472616e7366657220312045544820746f203078414243442e2e2e203c7363726970743e616c6572742831293c2f7363726970743e' as const,
    },
    expected: '0xf941af070de0f3096ac705c8be1489658487bbd18d2a96ddab70e4a87a3a5e54' as const,
  },
]

const PIPELINE_VECTORS = [
  {
    id: 'wyriwe-pipeline',
    label: 'sanitization_pipeline_hash = keccak256(utf8(cid) || raw_input_hash)',
    inputs: {
      spec_cid: 'ipfs://QmccvoM6aRVgZ2dtFWvT6Wm3DmTvoAUHHotK7uQufnStVR',
      raw_input_hash: '0x1c8aff950685c2ed4bc3174f3472287b56d9517b9c948127319a09a7a36deac8' as const,
    },
    expected: '0x5798efed4aa92f96a0622fc30268042b067294bdb5fd06f599bf8d84fd5d734b' as const,
  },
  {
    id: 'wyriwe-pipeline-case1',
    label: 'sanitization_pipeline_hash for ERC-8299 Case 1 (identity sentinel URI)',
    inputs: {
      spec_cid: 'ipfs://Qmccvom6aRVgZ2dtFWvT6Wm3DmTvoAUHHotK7uQufnStVR',
      raw_input_hash: '0x49a368dd77974bb589199333d0ee5e6796c1ae449b13b5336bdb5a3606ac4772' as const,
    },
    expected: '0x0bac6c485a2b53c833d464e1b41ff387363d1a529026984d7aff276cd1adec38' as const,
  },
  {
    id: 'wyriwe-pipeline-case2',
    label: 'sanitization_pipeline_hash for ERC-8299 Case 2',
    inputs: {
      spec_cid: 'ipfs://bafkreigh2akiscaildcqabsyg3dfr6chu3fgpregiymsck7e7aqa4s52zy',
      raw_input_hash: '0xf941af070de0f3096ac705c8be1489658487bbd18d2a96ddab70e4a87a3a5e54' as const,
    },
    expected: '0x6650cdd004e5a9a968838cb46a719130742b804a48a5bf36bfab815ee47ae5c6' as const,
  },
]

const COMMITMENT_VECTORS = [
  {
    id: 'wyriwe-commitment-case1',
    label: 'commitmentHash for ERC-8299 Case 1 and Case 3 values',
    inputs: {
      agent_id: '0x000000000000000000000000000000000000000000000000000000000000035c' as const,
      model_hash: '0x8209ab3880d92d34ec49492cc29881fc0f84320585c8ca989730764b5d5c9ce8' as const,
      input_hash: '0x49a368dd77974bb589199333d0ee5e6796c1ae449b13b5336bdb5a3606ac4772' as const,
      output_hash: '0xb244ca6861bb4505ea20daa57aa4e8c20e9da91728f2874458b1eb979de693f3' as const,
      timestamp: 1790000000n,
    },
    expected: '0xea3f7e0187df96ebedda5760f1abc6cbe1d2ed58753a6a4ed8035d7458d0c437' as const,
  },
]

// ── Conformance vector reader (secondary) ─────────────────────────────────

interface ConformanceVector {
  id: string
  step: string
  spec?: string
  desc?: string
  inputs: Record<string, unknown>
  expected: unknown
}

function loadConformanceVectors(step: string): ConformanceVector[] {
  const vectorsPath = path.resolve(
    fileURLToPath(new URL('.', import.meta.url)),
    '../../../../testkit/vectors/erc8299-wyriwe.vectors.json',
  )
  if (!existsSync(vectorsPath)) {
    console.warn('testkit vectors not found — skipping file-based conformance check')
    return []
  }
  const raw = readFileSync(vectorsPath, 'utf-8')
  const data = JSON.parse(raw) as { vectors: ConformanceVector[] }
  return data.vectors.filter((v) => v.step === step)
}

describe('ERC-8299 recompute functions', () => {
  describe('computeRawInputHash (wyriwe/raw)', () => {
    describe('inline golden vectors', () => {
      for (const vec of RAW_VECTORS) {
        it(vec.label, () => {
          expect(computeRawInputHash(vec.inputs.raw_input_hex)).toBe(vec.expected)
        })
      }
    })

    describe('conformance vectors from testkit', () => {
      const fileVectors = loadConformanceVectors('wyriwe/raw')

      if (fileVectors.length === 0) {
        it('(no testkit vectors to check — skipping)', () => {
          expect(true).toBe(true)
        })
        return
      }

      for (const vec of fileVectors) {
        it(`${vec.id}: ${vec.desc || vec.spec || '(no description)'}`, () => {
          const rawInputHex = vec.inputs.raw_input_hex as string
          const expected = vec.expected as string
          expect(computeRawInputHash(rawInputHex as `0x${string}`)).toBe(expected)
        })
      }
    })

    describe('edge cases', () => {
      it('handles empty input', () => {
        const result = computeRawInputHash('0x')
        expect(result).toBe('0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470')
      })

      it('handles single byte', () => {
        const result = computeRawInputHash('0x00')
        // Should be a valid 32-byte hash, distinct from empty input hash
        expect(result).not.toBe(computeRawInputHash('0x'))
        expect(result.startsWith('0x')).toBe(true)
        expect(result.length).toBe(66)
      })
    })
  })

  describe('computeCommitmentHash (wyriwe/commitment)', () => {
    for (const vec of COMMITMENT_VECTORS) {
      it(vec.label, () => {
        const v = vec.inputs
        expect(
          computeCommitmentHash(v.agent_id, v.model_hash, v.input_hash, v.output_hash, v.timestamp),
        ).toBe(vec.expected)
      })
    }

    it('changes when the timestamp changes', () => {
      const v = COMMITMENT_VECTORS[0].inputs
      const other = computeCommitmentHash(v.agent_id, v.model_hash, v.input_hash, v.output_hash, v.timestamp + 1n)
      expect(other).not.toBe(COMMITMENT_VECTORS[0].expected)
    })
  })

  describe('computeSanitizationPipelineHash (wyriwe/pipeline)', () => {
    describe('inline golden vectors', () => {
      for (const vec of PIPELINE_VECTORS) {
        it(vec.label, () => {
          expect(
            computeSanitizationPipelineHash(vec.inputs.spec_cid, vec.inputs.raw_input_hash),
          ).toBe(vec.expected)
        })
      }
    })

    describe('conformance vectors from testkit', () => {
      const fileVectors = loadConformanceVectors('wyriwe/pipeline')

      if (fileVectors.length === 0) {
        it('(no testkit vectors to check — skipping)', () => {
          expect(true).toBe(true)
        })
        return
      }

      for (const vec of fileVectors) {
        it(`${vec.id}: ${vec.desc || vec.spec || '(no description)'}`, () => {
          const specCid = vec.inputs.spec_cid as string
          const rawInputHash = vec.inputs.raw_input_hash as string
          const expected = vec.expected as string
          expect(
            computeSanitizationPipelineHash(specCid, rawInputHash as `0x${string}`),
          ).toBe(expected)
        })
      }
    })

    describe('edge cases', () => {
      it('handles with empty cid', () => {
        const rawHash = '0x1c8aff950685c2ed4bc3174f3472287b56d9517b9c948127319a09a7a36deac8' as const
        const result = computeSanitizationPipelineHash('', rawHash)
        // keccak256(utf8('') || 0x1c8a...)
        expect(result).toBeDefined()
        expect(result.startsWith('0x')).toBe(true)
      })

      it('produces different result for different cid', () => {
        const rawHash = '0x1c8aff950685c2ed4bc3174f3472287b56d9517b9c948127319a09a7a36deac8' as const
        const result1 = computeSanitizationPipelineHash('cid:a', rawHash)
        const result2 = computeSanitizationPipelineHash('cid:b', rawHash)
        expect(result1).not.toBe(result2)
      })
    })
  })
})
