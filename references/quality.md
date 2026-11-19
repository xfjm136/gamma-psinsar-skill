# Models and quality / 模型与质量

## Models / 模型

Local arc: phi_j = a_j * delta_v + b_j * delta_h + r_j.
Epoch: psi(t) = c + a(t)*v + H(t)*h + r(t).
Coefficients use actual UTC, signed phase/LOS conversion and native radar height response.
弧段估计速率差与残余高程差，历元联合估计速率和高程。系数由UTC、带符号转换和实际雷达高程响应确定，不能套用地区常量。

A*psi=phi recovers epochs after fixing a time datum; disconnected networks are rejected. Recover displacement as s * [(psi(t)-H(t)*h) - (psi(t0)-H(t0)*h)], preserving nonlinear residuals rather than synthesizing v*t.
时间网络须连通，指定基准后恢复历元。位移从高程改正的相位恢复，保留非线性变化。

fit_epochs.py reads a non-object NPZ containing epoch_phase, epoch_height_response, time_years and signed_m_per_rad. Optional epochs and point_index pass through. Use >=4 epochs and explicitly mask incomplete support; rank-deficient points are marked non-identifiable.
数值工具读取上述NPZ字段，可保留日期和点索引。至少4个历元，不完整支持须显式掩膜；退化几何标记为不可辨识。此最小数学要求不代表4景足以支撑科研PS时序。

## Calibration / 参数标定

DA 0.25/0.35/0.40, coherence 0.75 with 0.70 control, 800 m anchors, at least two paths and 60 m separation are starting values only. Baselines, search limits, terrain bounds and distances must match relief, density, atmospheric variability and deformation gradients.
上述数值仅为训练标定起点。基线、搜索范围、地形界限和近邻距离随地区、点密度、大气及形变梯度调整。覆盖不足须明确报告，不能靠插值制造观测点。

Model coherence measures phase-residual circular concentration. Closure and floating-point residuals measure internal consistency, not external displacement precision. DEM vertical datum, dry/wet delay and LOS signs must be verified; corrected atmosphere may still contain residual error.
模型相干性不同于幅度稳定性。闭合容限和回代精度不代表外部精度。须核验DEM基准、干湿延迟和LOS符号，大气改正后仍可能有剩余误差。

## Independent evidence / 独立证据

Partition before selection. Tune on training data only, including actual re-unwrapping where date selection affects ambiguity. Freeze model, reference and hashes before assessment. Routes sharing one acquisition have correlated errors; compare actual predictions with a zero-relative-velocity model.
先分组后选择。训练阶段标定，日期取舍涉及模糊度时实际重解缠。固定模型和参考后再独立评价，说明共享影像误差相关，并提供零速率对照。

Use external GNSS/stable-area evidence when available; otherwise label the datum internal relative. Preserve actual integer-branch changes and propagate dense-point sensitivity using accepted anchor paths. Flags do not prove a physical correction.
有外部资料时验证参考，否则标明内部相对基准。整周标记来自实测分支差异，加密标记沿实际路径传播，不能称为已证实的物理误差修正。

East/Up from two tracks needs a north-motion constraint, actual look vectors, matched support, quality masks and conditional error propagation. Wide AOIs, polar/dateline crossings, sparse support and rank deficiency require redesign or partitioning.
双轨分量恢复需要运动约束，不是无约束三维反演。广域、跨投影区、极地、稀疏覆盖和退化几何需要分块或重新设计。
