---
name: gamma-psinsar-skill
description: Configure and perform region-independent Sentinel-1 TOPS PS-InSAR work with user-installed GAMMA on Ubuntu 24.04 via SSH or WSL. Check or install MintPy, ISCE2 and GMT, configure private data credentials, calibrate parameters, execute evidence-gated stages and deliver bilingual methods and figures.
---

# GAMMA PS-InSAR Skill / GAMMA PS-InSAR 技能

Read [README](README.md), then [environment](references/environment.md), [workflow](references/workflow.md) and [quality](references/quality.md) as relevant. Follow the canonical stage order in scripts/workflow_spec.json, also used to generate both language figures. Read the implementation before changing an existing project.

先读中英对照README，再按当前任务读取环境、流程和质量说明。执行顺序与中英流程图共同来源为scripts/workflow_spec.json。续跑先核对输入、配置和已完成阶段。

## Operational requirements / 执行要求

- Run processing inside Ubuntu 24.04, locally through WSL or on a user-selected SSH host. Windows is the control client. Check OS, CPU architecture, RAM, free disk, conda and fonts before installing. Remote identity/host and proxy come from the user; never invent them.
- 处理端必须为Ubuntu 24.04，可通过WSL或SSH访问。先检查环境。用scripts/setup_environment.py准备独立开源环境，不改已有base环境。仅在当前任务授权安装时使用--apply；不要因使用本skill就改动无关远程主机。
- GAMMA is commercial: the user supplies and installs it and arranges licensing. Never download, redistribute or patch GAMMA binaries, manuals or licenses. Doctor checks executable availability; command discovery alone does not establish a valid license. Run a user-authorized small smoke operation and retain its result.
- GAMMA由用户自行安装和授权。MintPy、ISCE2、GMT及科学依赖可协助安装。先运行scripts/doctor.py，缺少GAMMA时准确报告阻塞项。
- Configure provider accounts locally with scripts/configure_credentials.py or provider-native files. Never ask users to paste passwords/tokens into chat. Never read values into commentary, process arguments, Git commits or public artifacts. Authentication presence is not proof of live service access or accepted terms.
- 下载凭据只保存到仓库和项目外的私密目录。确认用户已接受数据条款；按选用数据源检查Earthdata/ASF、CDS和可选CDSE账户。网络失败不得通过公开记录密钥来排错。
- Create a fresh project.json from templates/project.example.json. Set AOI GeoJSON, projected metric CRS, acquisition UTCs, orbit IDs, training/holdout split, DEM vertical datum and numerical/spatial references. No geography, observation date, track, user home or drive is built into the workflow.
- 地区迁移必须核验投影、DEM基准、地形范围、季节覆盖与参考区，不能仅更换地名。广域、跨日期线/投影分区、极地与强去相关区域需要分块或重新设计；不承诺所有地区都有足够PS。
- Derive and review stage adapters using the installed GAMMA version's user-provided help and actual input metadata. A command array must invoke real processing, write measured evidence and honor project paths. scripts/pipeline.py checks order, dependencies and hashes; it does not invent native TOPS/ESD command parameters.
- 各阶段必须执行真实数据处理并产生实测证据，不能用固定passed文件、插值速率或测试数据伪造完成。配置模板故意不附通吃所有GAMMA版本的命令；agent需在已满足环境、账户和项目输入的基础上配置适配器。
- Use scripts/gamma_fit_arcs.py for reviewed native GAMMA arc fits and scripts/ps_math.py and scripts/fit_epochs.py for reusable time-network recovery and joint velocity/height inversion. Calibrate thresholds on training data, record alternatives and actual re-unwrapping. Preserve residual/nonlinear motion in epoch displacement.
- 固定模型/参数/参考与哈希后才运行独立验证。若根据验证调参，该组数据不再是独立测试，须披露并重新划分。将闭合容限、浮点回代精度与外部位移精度分开。
- No unrequested HyP3 submissions, raw data deletion, disk mounts or storage expansion. Keep data in the user-authorized project and named expansion directories. SSH connection is not authorization to change other locations.
- SBAS/MintPy and two-track decomposition are optional branches requiring a suitable network and explicit scope. Two-track East/Up decomposition needs a stated north-motion assumption and actual look vectors.
- 中英README、方法说明、图件和参数必须一致。输出速率、位移序列、残余高程、条件误差、参考/整数周敏感性与独立评分。复制交付附索引和SHA-256。

## Validation and publication / 验证与发布

Run unittest discovery and scripts/release_check.py before sharing. Scan an explicit allowlisted working tree and the staged Git content, not only ignored-file patterns. No private project reports, account names, study boundaries, source paths, data or previous private Git history belong in a public release.
发布前运行测试与隐私扫描，检查暂存内容。科学可用性必须基于真实数据验收；软件单元测试通过不能称为跨区域科学验证完成。
