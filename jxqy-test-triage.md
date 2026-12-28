# Remaining Docker test failures

The saved local assets mount is working. The installed collection contains JXQY2, XJXQY and YYCS, plus common/engine resources. The observed full run has 149 tests: 121 passed, 27 failed and 1 skipped.

The categories below identify current blockers; they do not prove that supplying absent packs will make every assertion in those tests pass. No tests were skipped or weakened during this investigation.

## Independent reproduction

`jxqy-skill-tree-runtime-tests` and `jxqy-partner-equipment-transfer-tests` both fail without the external asset mount. They create their own temporary fixtures. Their failures require investigation of implementation/fixture behavior rather than more downloaded MOD data.

Evidence: `/tmp/jxqy-isolated-assertion-failures.log`.

## Per-test findings

| Test | Current blocker | Evidence |
| --- | --- | --- |
| jxqy-scaffold-test-mod-contracts | Missing collection data | Moon Mei Er tooltip/window.ini is absent. |
| jxqy-platform-project-source-contracts | Missing collection data | Xinyue initial-save template is absent. |
| jxqy-menu-input-catalog-contracts | Mixed: catalog drift and absent resources | Unclassified UI types, unregistered creation sites, stale source baselines, and missing MOD UI files. |
| jxqy-npc-targeting-tests | Missing collection data | MOD combat fixture and required combat profiles do not load. |
| jxqy-npc-runtime-persistence-tests | Missing collection data | Xiaoxiang and formal Yuchen NPC/reward resources are absent. |
| jxqy-magic-derived-runtime-tests | Missing collection data | Area magic files from Chenghe and Sword of Fate 4/5/6 are absent. |
| jxqy-magic-experience-tests | Missing collection data | Xiaoxiang/YYCS revision support-magic profiles are absent. |
| jxqy-skill-tree-runtime-tests | Independent assertion failure | Invalid references/levels/coordinates rejection assertion fails in a self-contained fixture. Reproduced without external assets. |
| jxqy-core-lifecycle-tests | Mixed: absent content and content assertions | Missing authored difficulty/level/tower/heart-battle fixtures; Hanbo routing assertions also fail. |
| jxqy-current-mod-compatibility-tests | Missing collection data | Actual cooldown bindings and talent-query NPC data do not load. |
| jxqy-moonlight-departure-tests | Content or behavior mismatch; unresolved | Published Yang partner state does not satisfy the feature/equipment/learned-skill assertion despite the base YYCS pack being present. |
| jxqy-bilibili-story-feedback-tests | Content or behavior mismatch; unresolved | Actual Hanbo Event/Result routing and sealed-dungeon behavior assertions fail. |
| jxqy-production-attack-file-tests | Missing collection data; unhandled exception | Recursive iteration of assets/江湖余尘/ini/npc aborts because the directory is absent. |
| jxqy-full-attack-save-tests | Missing collection data | JIANGHU_YUCHEN_2 profile cannot be selected for full reload. |
| jxqy-magic-hit-save-comparison-tests | Missing collection data | Production content/UI dependency order cannot be resolved for absent packs. |
| jxqy-magic-hit-environment-tests | Missing collection data | Production content/UI dependency order cannot be resolved for absent packs. |
| jxqy-warning-lifecycle-diagnostic-tests | Missing collection data | Actual Yuchen content/UI dependencies cannot be resolved. |
| jxqy-release-timing-tests | Missing collection data | Author/test MODs and Sword of Fate packs are required but not installed. |
| jxqy-equipment-replacement-save-tests | Missing collection data | Real equipment-replacement resource profile cannot be selected. |
| jxqy-dynamic-magic-list-save-tests | Missing collection data | mod_test_magic_morph_replace.ini and other explicit MOD test fixtures are absent. |
| jxqy-full-experience-save-tests | Missing collection data | Actual Yuchen talent-jump resource chain is absent. |
| jxqy-character-caster-save-tests | Missing collection data | Base-pack cases run, but the JIANGHU_YUCHEN_2 case cannot select its profile. |
| jxqy-partner-equipment-transfer-tests | Independent assertion failure | Synthetic random-item write-failure and purchase-notice assertions fail. Reproduced without external assets. |
| jxqy-gamepad-essential-ui-tests | Mixed: absent packs and UI assertions | Published MOD title packs are absent; scrollbar/resize/description assertions also fail. Some assume more packs than the three available. |
| jxqy-gamepad-surface-contract-tests | Missing collection data | Startup contract expects at least 11 enabled packs; the installed collection contains 3. |
| jxqy-real-assets-gamble-resource-tests | Missing collection data | Author MOD/test/fallback smoke packs are absent. |
| jxqy-relative-assets-release-tests | Missing collection data | The same real-assets smoke checks require absent author MOD/test/fallback packs. |

## Next work

1. Investigate the two self-contained assertion failures as separate runtime/test fixes.
2. Reconcile source-only catalog entries with the current code, preserving the contract checks.
3. Supply a compatible complete local authored/test collection for the resource-dependent tests.
4. Investigate Moonlight/Hanbo/UI assertions with matching content before classifying them as runtime defects or stale expectations.

No gameplay source changes, commits, pushes or PR actions were made for this triage.
