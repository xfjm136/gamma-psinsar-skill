# GAMMA PS-InSAR Skill / GAMMA PS-InSAR 技能

A region-independent, agent-assisted skill for Sentinel-1 TOPS PS-InSAR: Ubuntu setup, private provider accounts, reusable numerical algorithms, evidence-gated orchestration and bilingual methods figures.

面向Sentinel-1 TOPS数据的跨区域、agent辅助PS-InSAR技能，包含Ubuntu环境准备、私密账户配置、通用数值算法、带证据门槛的阶段编排和中英流程图。适用于具有足够稳定散射体的陆地区域；大范围、低相干、极地及不同传感器需要调整分块、模型或数据适配器。

**Scope:** This is a processing skill and numerical toolkit, not a universal one-command GAMMA driver. Once prerequisites are ready, the agent configures actual acquisition metadata and version-specific native adapters. No real SAR data, credentials, private project examples or commercial software are included.

**边界：** 不承诺安装依赖后即可对任意数据无配置一键运行。环境与账户就绪后，skill负责建立项目配置、检查实际成像几何并配置GAMMA版本对应的处理适配器。软件测试通过不等于新地区科学精度已经验证。

## Requirements / 使用要求

| Requirement | 要求 |
|---|---|
| Ubuntu 24.04 through SSH or WSL | 处理端为Ubuntu 24.04，可通过SSH或WSL访问，Windows作为控制端 |
| User-installed and licensed GAMMA | GAMMA为商业软件，用户自行取得、安装和授权，skill仅检查并使用 |
| MintPy, ISCE2, GMT and science dependencies | 需要MintPy、ISCE2、GMT及科学依赖，缺失时可协助安装到独立环境 |
| Local provider accounts and accepted terms | 按来源配置Earthdata/ASF、CDS及可选CDSE账户，接受相应条款 |
| AOI, UTC interval, acquisition partitions, DEM datum, metric CRS | 配置研究区、UTC时段、成像分组、DEM基准和米制投影 |
| Adequate disk, memory and representative pilot data | 估算磁盘与内存，先用代表性小规模数据验收 |

## Install and invoke / 安装与调用

Clone this repository into the local skill directory under the name gamma-psinsar-skill, or use a supported skill installer. Keep data in a separate private project.

将本仓库作为gamma-psinsar-skill放入本机skills目录，或使用技能安装工具。数据保存在独立私密项目中。

> 使用 $gamma-psinsar-skill 检查Ubuntu环境和本机账户，建立研究区与时段配置，先验收小规模数据，再按流程图推进PS-InSAR处理。

> Use $gamma-psinsar-skill to inspect the Ubuntu host and local accounts, configure the AOI and acquisitions, validate a pilot, and follow the PS workflow.

## Prepare the environment / 准备环境

Run inside the selected Ubuntu 24.04 host. Existing environments are inspected first; base and GAMMA installations are not overwritten.

以下命令在选定的Ubuntu中运行。已有环境先检查，不覆盖base或GAMMA安装。

    python3 scripts/setup_environment.py --prefix "$HOME/insar-runtime"
    # Inspect the plan; use --apply when installation is within the task.
    python3 scripts/setup_environment.py --prefix "$HOME/insar-runtime" --bootstrap-miniforge --apply

The installer creates separate science and isce environments from conda-forge. Optional Miniforge bootstrap verifies the official SHA-256. Solver availability varies by architecture/package versions. Save explicit versions and run actual import/runtime checks.

安装器分离科学环境和ISCE环境。可选Miniforge引导会先校验官方SHA-256。不同架构和软件版本可能有求解差异，安装后应实际检查并保存清单。本仓库测试不会自动下载大型依赖或替代GAMMA许可验收。

## Configure accounts privately / 私密配置账户

    python3 scripts/configure_credentials.py earthdata
    python3 scripts/configure_credentials.py cds
    # Only when using CDSE:
    python3 scripts/configure_credentials.py cdse

Inputs are hidden local terminal prompts. Files default to ~/.config/psinsar, outside the repository and project, mode 0600. Existing files are not overwritten. Never send account values to chat, screenshots, command arguments or Git. File presence does not prove live access or acceptance of dataset terms.

账户只在Ubuntu本机隐藏输入，默认写入仓库与项目外的~/.config/psinsar，权限0600，不覆盖已有文件。不要在聊天、截图、命令参数或Git中填写真实密钥。文件存在不等于服务认证或数据条款已经通过。

## Configure and process / 配置与处理

1. Copy templates/project.example.json to a private project. Set AOI, UTC interval, metric CRS, DEM datum and runtime paths. Each track declares id, training_dates, holdout_dates and a training reference_date.
2. Run doctor.py with the selected science Python and --config pointing to the private configuration. Fix missing requirements. The user must supply GAMMA and verify a real licensed smoke operation.
3. Configure reviewed command arrays, inputs, outputs and measured evidence reports using the installed GAMMA interface and actual SLC metadata.
4. Run pipeline.py plan --config /path/to/project.json, then pipeline.py run --config /path/to/project.json --until export.
5. Calibrate using training data, freeze before independent assessment, and retain uncertainty and limitations.

1. 从模板建立私密项目配置，填写研究区、时段、投影、高程基准和路径，各轨声明训练、预留及参考日期。
2. 用科学环境Python运行doctor，逐项解决缺失依赖。GAMMA由用户安装，并通过真实小规模操作确认可用。
3. 按GAMMA版本和输入几何配置命令、输入输出及实测证据，不能照搬其他地区参数。
4. 先检查计划，再逐阶段运行；失败时停止。只有输入、参数、依赖和输出哈希一致才复用成果。
5. 训练阶段标定参数，模型固定后评价预留日期，随成果交付质量与误差解释。

The template deliberately contains no fabricated dates or universal native GAMMA commands. The agent supplies adapters from actual inputs; empty stages stay blocked. The freeze stage is built in. Other stages require reviewed real-data adapters with artifact-linked evidence.

模板不会伪造日期或给出通吃所有GAMMA版本的命令。agent根据实际输入配置适配器，未配置的阶段保持阻塞。冻结阶段由执行器实现，其余阶段执行经过检查的真实数据处理，并提供与实际文件关联的证据。

## Workflow / 处理流程

### 中文

![中文流程图](assets/figures/workflow_zh.png)

[SVG](assets/figures/workflow_zh.svg) · [PDF](assets/figures/workflow_zh.pdf)

### English

![English workflow](assets/figures/workflow_en.png)

[SVG](assets/figures/workflow_en.svg) · [PDF](assets/figures/workflow_en.pdf)

The runner uses scripts/workflow_spec.json; the approved figure layout maps to these stages through assets/figure_stage_map.json. The main path covers partitioning, TOPS registration, PS selection, point interferometry, corrections, arc fitting, unwrapping/closure, densification, epoch inversion, robustness, freeze, independent assessment and export. Model/auxiliary boxes explain the scientific relationships.

执行器与中英图通过阶段映射保持对应，图件沿用已确认的分区与连线结构，模型与辅助改正框解释科学关系。详见[流程与适配器](references/workflow.md)及[模型与质量](references/quality.md)。SBAS/MintPy和升降轨分解是按需分支，不自动提交付费任务，也不假设任意三维运动可解。

## Privacy and validation / 隐私与验证

    python -m unittest discover -s tests -v
    python scripts/release_check.py
    python scripts/release_check.py --staged

Public files contain generic instructions and algorithms. No previous project reports, original private script archives, account settings, data, source paths or private Git history belong here. Adapters and logs stay local unless reviewed for sharing. Scan staged content as well as the working tree.

公开文件只包含通用说明与算法，不含既往项目报告、原私有脚本归档、账户设置、数据、个人路径或私有Git历史。本地适配器和日志不自动公开；发布前审查工作区和暂存内容。

Tests check synthetic recovery, identifiability, nonlinear displacement retention, path containment, credential permissions, dependency invalidation and freeze order. They are not GNSS validation, full licensed processing or proof of installation compatibility everywhere.

测试验证软件数值和执行约束，不能替代外部GNSS、真实GAMMA全链或各架构安装验收。阈值是标定起点，闭合容限不是外部位移精度，内部参考也不是绝对稳定基准。

## Official references / 官方依据

- [MintPy installation](https://mintpy.readthedocs.io/en/latest/installation/) / MintPy安装。
- [ISCE2](https://github.com/isce-framework/isce2) / ISCE2依赖和安装。
- [GMT installation](https://docs.generic-mapping-tools.org/latest/install.html) / GMT依赖。
- [Miniforge](https://github.com/conda-forge/miniforge) / conda-forge环境引导。
- [CDS setup and terms](https://cds.climate.copernicus.eu/how-to-api) / CDS令牌和数据条款。
- [Earthaccess authentication](https://earthaccess.readthedocs.io/en/latest/user-reference/authenticate/) / Earthdata认证。
- [CDSE token documentation](https://documentation.dataspace.copernicus.eu/APIs/Token.html) / 可选CDSE认证。

MIT-licensed code. Third-party packages and data retain their terms; GAMMA is not redistributed.
代码采用MIT许可，第三方软件和数据仍受各自条款约束，不分发GAMMA。
