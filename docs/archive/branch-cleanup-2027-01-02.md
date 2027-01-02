# 已合并 `muse/*` 分支清理清单（2027-01-02，Database）

> 清理计划 Database 部分：删除前先存档本清单。判定标准：关联 PR 已合并（`merged_at` 非空），或无 PR 且相对 `main` ahead=0（提交已全部进入 main）。PR 未合并的分支一律保留，不在本轮范围。
> 删除后如需找回：分支 tip SHA 见下表，可用该 SHA 重建分支；已合并 PR 的 head 亦可经 `refs/pull/<PR号>/head` 找回。squash/rebase 合并的分支相对 main ahead>0 属正常现象，其内容已随 PR 合并进入 main。
> 基准：`main` = `af69f263b11a5bd39df67020b50a3f3ad7e4b5dc`（2027-01-02 清理开始时核对）。执行状态已于回填提交中更新：27 个分支已删除，保留分支未动；清理 PR 自身分支 `muse/cleanup-database-20270102`（head `b7627aa20828ab1d30ac1cb4e90aed63b83a389d`，PR #31 已合并）亦已删除。

| 分支 | tip SHA | 关联 PR | 相对 main | 处理 | 执行状态 |
|---|---|---|---|---|---|
| `muse/china-list-database-20270102` | `e63938759c857e1d01f2865c495baa4e020786a1` | #28（merged 2027-01-01T23:13:10Z） | ahead 0 / behind 9 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/classification-audit-buildid-20270102` | `dc04664f24994b78bdcfffb5528e2dee5b20efc6` | #17（merged 2027-01-01T16:34:17Z） | ahead 0 / behind 77 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/decision-brief-pending45-20270102` | `09c878e9ddbbe58a9e42c305c5499e40f272a41f` | #19（merged 2027-01-01T19:24:42Z） | ahead 0 / behind 75 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/docs-governance-20270102` | `c0402dee72ade5eb0bc2497620186a217ba84a96` | #18（closed，未合并） | ahead 4 / behind 76 | 保留（PR 未合并，不在本轮清理范围） | 保留未删（待单独决策） |
| `muse/docs-governance-20270102b` | `4e826b77080a0b9bc28773678217b4f4089607e6` | #20（merged 2027-01-01T19:34:06Z） | ahead 0 / behind 71 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/item1-cross-repo-audit-20270101` | `cf1c9fae6b3b713802bb1c10182e7575eaf73cd8` | #14（merged 2027-01-01T15:40:44Z） | ahead 2 / behind 83 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/p1-matcher-equal-approval-20270102` | `16bfaa756e208ef6ac416b0ffb9d08eca1f8e070` | #15（merged 2027-01-01T16:05:49Z） | ahead 0 / behind 81 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/p2p3-leading-dot-subset-20270102` | `5b2822c82bb107e995415a36c0918d084535c34c` | #16（merged 2027-01-01T16:22:27Z） | ahead 0 / behind 79 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/pending548-classification-20270101` | `1cf534f63d1b3121d39449b56afa0a8e1f7a1274` | #13（merged 2027-01-01T15:28:38Z） | ahead 0 / behind 84 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/pin-upgrade-backfill-20270102` | `a54d90da60571a19d260c1ba35f07b9559185777` | #27（merged 2027-01-01T22:31:53Z） | ahead 0 / behind 26 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/snapshot-ci-workflow-20270101` | `150b0965b8b02a29d40cf4f9665d532b3de7a98e` | — | ahead 0 / behind 82 | 删除（无 PR，提交已全部进入 main） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/snapshot-ci-workflow-20270102` | `2e6c90755ebedf3b89e275d8580172184e94f61e` | #21（merged 2027-01-01T19:58:34Z） | ahead 0 / behind 68 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/stage1-build-internal-snapshot` | `a0e696c050a8ac7ce864aa1330e0c3178b0eba85` | #4（merged 2027-01-01T11:06:21Z） | ahead 0 / behind 102 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/stage1-canonicalize-v2fly-only` | `99f948fbb5bf9e914c76dec21bd81dd939478533` | #2（merged 2027-01-01T10:41:37Z） | ahead 1 / behind 106 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/stage1-ci-internal-snapshot` | `73078861777be98862830f22dae46e6ad03fdd1b` | — | ahead 0 / behind 101 | 删除（无 PR，提交已全部进入 main） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/stage1-closeout-docs` | `2fa1939c020779b09b6e254c3f95e435e68a1647` | #5（merged 2027-01-01T11:17:53Z） | ahead 0 / behind 100 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/stage1-internal-snapshot-manifest` | `31a0ef8c9b7400da55ee1ac50d70d1d96cdb9bfb` | #3（merged 2027-01-01T10:46:26Z） | ahead 0 / behind 104 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/stage2-as-parity-gate` | `674ec60426afe7637828008b23abc9b3544959a3` | #7（merged 2027-01-01T12:19:25Z） | ahead 0 / behind 96 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/stage2-decision-pack` | `a61648850cd507ff23ae0bda2c1da229cf3a695e` | #6（merged 2027-01-01T12:11:21Z） | ahead 0 / behind 98 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/stage2-first-batch-approval` | `2bbf06d8803b980c7b509669b795bfc3cd9022b3` | #10（merged 2027-01-01T12:41:40Z） | ahead 0 / behind 90 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/stage2-mapping-approval-mechanism` | `0a06a02ea1282ff14519ac3972d495ef231be845` | #8（merged 2027-01-01T12:21:45Z） | ahead 0 / behind 94 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/stage2-merged-snapshot-builder` | `dea5a6eb8db2b6591681d8ebe24ea0160a0ab37b` | #9（merged 2027-01-01T12:24:29Z） | ahead 0 / behind 92 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/stage2-option-a-v2-reapproval` | `55a91ef17b480cfbdc64e67d4efc40728298ff52` | #11（merged 2027-01-01T13:48:24Z） | ahead 0 / behind 88 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/step1-subset19-license-20270101` | `5133bab73122afb0b077f714f484be5c7c7a9d90` | #12（merged 2027-01-01T15:15:08Z） | ahead 0 / behind 86 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/takeover-log-20270101` | `bb5a3bee660be0a5914fcb36e176dc9cb9a0202f` | #1（merged 2027-01-01T10:32:23Z） | ahead 1 / behind 107 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/upstream-pin-upgrade-20270102` | `d231e30d976d3f0925a33401487c8f12d94da66e` | #26（merged 2027-01-01T22:00:54Z） | ahead 0 / behind 28 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/workflow-pin-log-20270102` | `a9d956dc48a388bfa619c87b94a9e83dadd4ae41` | #23（merged 2027-01-01T20:11:56Z） | ahead 0 / behind 49 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |
| `muse/workflow-pin-sha-20270102` | `a2c7ff2833c0e15d36c1df1f402c6742673caeef` | #22（merged 2027-01-01T20:04:17Z） | ahead 0 / behind 52 | 删除（PR 已合并） | 已删除（2027-01-02，PR #31 合并后按清单执行并回读核对） |

合计：`muse/*` 分支 28 个，删除 27 个，保留 1 个（`muse/docs-governance-20270102`，其 PR 关闭未合并、已被后续分支取代，是否删除待单独决策）。
