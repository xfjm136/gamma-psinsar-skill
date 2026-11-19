# Workflow contract / 流程与适配器契约

The agent configures native commands from the installed GAMMA interface and actual data. The orchestrator manages order, evidence and hashes; it is not a universal raw-SLC driver. Validate a representative real-data pilot before scaling up.
agent按本机GAMMA接口和实际数据配置命令，执行器负责顺序、证据、哈希与续跑。完成环境、账户和项目输入后，先验收代表性真实数据再扩展。

## Canonical stages / 统一阶段

inventory → coregistration → candidate_selection → interferometry → corrections → arc_fitting → unwrapping_quality → densification → epoch_inversion → robustness → freeze → independent_validation → export

Definitions and checks are in scripts/workflow_spec.json; both figures derive from this file. Completing an independent assessment does not mean every prediction is scientifically adequate: retain residuals, zero-velocity comparison and limitations.
阶段和检查项统一保存在JSON中，图件通过阶段映射保持一致。独立评分完成不代表预测通过全部科学判据，须保留实际误差、零速率对照与解释边界。

## Adapter record / 适配器记录

Each stage declares commands as argument arrays, inputs, outputs and an evidence path. Include adapter source and all read dependencies in inputs, and binary artifacts as well as summaries in outputs. All paths remain inside the project. This minimal runner does not implement external-storage aliases.
各阶段声明命令数组、输入、输出及证据。适配器源文件和读取依赖列入inputs，二进制结果也列入outputs。路径只能在项目内，最小执行器不实现跨盘逻辑别名。

An evidence JSON has stage matching the stage ID, status equal to passed, and checks keyed by every required check name. Each check has passed=true, artifact pointing to a project-local measurement file, and sha256 matching that artifact. Referenced artifacts must be declared inputs or outputs.
证据JSON包含匹配的stage、passed状态和所有必需checks。每项含passed=true、实测文件artifact及匹配的sha256，引用文件须属于声明输入或输出。

The real measurement must include residuals/support/thresholds/units/sample selection/metadata. Artifact-linked booleans alone do not establish scientific truth. Review custom adapters before use. Do not manufacture passed files or use test arrays as observations.
真实文件需含残差、支持数、阈值、单位、样本选择与元数据。执行器核验哈希，不能替代适配器科学正确性审查；禁止伪造passed文件或把测试数据作为实测。

Nonzero exits, missing evidence/output or changed hashes stop progress. --rerun reruns commands without deleting scientific data; adapters must handle pre-existing outputs safely. Freeze stores the current dependency/config signature before independent assessment. Parameter changes invalidate freeze and later receipts.
命令失败、缺失证据或哈希变化会停止。重算不自动删除旧数据，适配器须安全处理。固定配置后再独立验证，训练参数变化使冻结与下游记录失效。

## Backend checklist / 实际后端处理要求

- Inventory: verify SLC/SAFE complex samples, actual UTC, precise orbits, AOI coverage and disjoint dates.
- TOPS: intensity/ESD registration with per-subswath postfit residual/support.
- Phase: measured multi-reference points; flat/DEM removal; dry/wet ERA5 and LOS tide corrections; actual height response.
- Model: GAMMA def_mod_pt or validated equivalent; verify reconstructed phase, temporal/spatial cycles and complex congruence.
- Densification: real candidate phases, distinct accepted anchors, consistent paths and path provenance.
- Epoch model: joint velocity/height fit using actual acquisition times, retaining nonlinear displacement.
- Robustness: training threshold/date/correction/reference trials with real re-unwrapping.
- Export: geocode, align PS/time indices, retain flags, conditional errors and limits.

中文对应：原生复数与UTC核验；强度/ESD与分条带后测；实测点相位和几何/ERA5/潮汐改正；弧段模型、闭合及同余；多锚点实测加密；保留非线性的历元恢复；训练稳健性及冻结后独立评分；带质量信息的地理编码输出。

MintPy/SBAS and East/Up decomposition are optional and need suitable networks, actual look geometry, quality evidence and explicit scope. Installed packages do not imply completed processing.
MintPy/SBAS和双轨分解按需另建网络及验收，安装软件不等于已完成处理。

## Native arc helper / 原生弧段工具

scripts/gamma_fit_arcs.py invokes the user's installed def_mod_pt on prepared native SLC parameters, ITAB, orbit baseline, int32 arc-point coordinates and complex arc observations. It checks output dimensions, residual-derived coherence and reconstruction using supplied native height/time coefficients. All search limits and reconstruction tolerance are explicit calibrated arguments.

该工具复用原生弧段拟合接口，输入为已准备的原生参数、干涉表、基线、弧点和复数相位；数值矩阵通过coefficients NPZ的rate_to_phase与height_response提供。必须核对这些系数与原生观测几何一致。各搜索界限需明确填写，不使用固定地区常量。它不能替代上游TOPS配准，也不能跳过下游空间/时间闭合及冗余路径检验。

The helper is executable support for one backend stage, not a claim that every GAMMA release has been integration-tested. Review the installed command help and pilot output before using it on a production stack.
它是可执行的阶段支持工具，不代表已对所有GAMMA版本完成集成测试；先核对本机帮助与小规模结果。
