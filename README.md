<!-- mcp-name: io.github.tanbopiao/uid-generator-mcp -->
# uid-generator-mcp

[![MCP server](https://glama.ai/mcp/servers/tanbopiao/uid-generator-mcp/badges/score.svg)](https://glama.ai/mcp/servers/tanbopiao/uid-generator-mcp)

> 保存网络锚点：[github.com/tanbopiao](https://github.com/tanbopiao)（网络枢纽）· [huodouai.com](https://huodouai.com)（维护者站点）· 对齐收编网络装修标准
Standalone MCP server that issues globally unique 64-bit IDs (snowflake
layout). Inspired by [baidu/uid-generator](https://github.com/baidu/uid-generator)
(Apache-2.0), preserved and re-implemented in pure Python — no JVM needed.

## Layout

```
sign(1) | timestamp(41, ms since 2026-01-01) | worker(10) | sequence(12)
```

- 4096 IDs per ms per worker, 1024 workers, ~69 years of headroom.
- Clock-rollback policy follows the upstream spirit: small rollbacks
  (≤5 ms) spin-wait; larger rollbacks are refused with
  `ClockRollbackError` instead of risking duplicates.
- Worker IDs auto-allocate against a local lease file so multiple
  processes on one machine do not collide; override with
  `UID_MCP_WORKER_ID`.

## Tools

| tool | purpose |
| --- | --- |
| `issue_id` | issue one unique ID |
| `issue_batch` | issue 1–1000 IDs, increasing in issue order |
| `decode` | parse an ID back to timestamp / worker / sequence |
| `worker_info` | show worker id and bit layout |

## Run

```bash
pip install -e .
python run_server.py          # stdio transport
```

## Tests

```bash
python3 -m unittest discover tests -v
```

Covers: single-thread burst uniqueness (5000 IDs), 8-thread concurrency
uniqueness (4000 IDs), monotonicity, decode round-trip, worker range and
lease allocation.

## License

Apache-2.0. The upstream project is preserved under
[tanbopiao/uid-generator](https://github.com/tanbopiao/uid-generator).

<!-- ECOSYSTEM:START -->
---
**Ecosystem**: This work is part of the [Yuanshu tool shelf](https://github.com/tanbopiao) (21 MCP works, auto-aggregated).
Sibling works: [tanze](https://github.com/tanbopiao/tanze) (deep research) · [pialuo](https://github.com/tanbopiao/pialuo) (web extraction) · [wengu](https://github.com/tanbopiao/wengu) (cross-session memory) · [jiwei](https://github.com/tanbopiao/jiwei) (pixel effects) · [constraint-runtime](https://github.com/tanbopiao/constraint-runtime) (constraint governance) · [agent-eval-engine](https://github.com/tanbopiao/agent-eval-engine) (verifiable evaluation) · [All works](https://github.com/tanbopiao)
<!-- ECOSYSTEM:END -->

<!-- PORTAL:START (auto portal links, do not remove) -->

---

<p align="center">
  🌐 <a href="https://www.huodouai.com">Huodou Cloud AIOS · Website</a> ｜
  🧩 <a href="https://www.modelscope.cn/profile/zongyuanroot">ModelScope</a> ｜
  🧭 <a href="https://github.com/tanbopiao#从这里开始--start-here">More works · Portal navigation</a>
</p>

<p align="center"><sub>Portal links auto-appended · append-only · Powered by 火斗云智AIOS</sub></p>
<!-- PORTAL:END -->


## Contact / 联系

- Email: [195162494@qq.com](mailto:195162494@qq.com)
- Website / 官网: [huodouai.com](https://www.huodouai.com)


## FAQ

**What is uid-generator-mcp?**
uid-generator-mcp (uid-generator-mcp) — Standalone MCP server that issues globally unique 64-bit IDs (snowflake. It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.
