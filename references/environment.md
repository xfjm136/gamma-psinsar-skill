# Environment and accounts / 环境与账户

Use Ubuntu 24.04 on a user-selected SSH host or WSL distribution. Check OS, architecture, memory, disk and approved storage directories. No arbitrary host changes, accounts or mounts. Large AOIs may need tiling, a suitable CRS and larger resources.
处理端使用用户指定的Ubuntu 24.04 SSH主机或WSL。核验系统、内存及获准目录空间，不擅自建立账户、修改主机或挂载。大区域需要合适投影、分块与资源配置。

The installer can create separate open-source conda environments and optionally bootstrap Miniforge with a verified checksum. It does not use sudo, alter shell startup files or overwrite existing environments. ISCE2 is isolated from science dependencies to reduce conflicts.
安装器可建立独立开源环境，不使用sudo、不改shell启动文件、不覆盖已有环境。ISCE2单独安装以减少依赖冲突。

GAMMA is user-installed commercial software. Set gamma_home to the module parent and set the science/ISCE Python and GMT paths in private project.json. Runtime command presence is not a valid-license guarantee. Native adapters must use the user's installed help and establish appropriate module PATH/environment.
GAMMA由用户安装授权。私密配置中填写模块父目录、Python及GMT路径。命令存在不代表许可已验收，须进行用户授权的真实小规模操作；适配器遵循本机版本说明建立环境。

The figure renderer accepts --font for a legally installed TrueType CJK font. On Ubuntu a suitable CJK font can be installed separately, for example fonts-noto-cjk; font format compatibility must be checked. No proprietary font is redistributed.
图件使用本机合法中文字体，支持--font指定TrueType字体，Ubuntu可另行安装适用中文字体并检查格式兼容性，不随仓库分发商业字体。

| Provider | When needed / 使用条件 | Private file |
|---|---|---|
| Earthdata / ASF | Protected SAR downloads / 相应SAR下载 | earthdata.netrc |
| CDS | ERA5 download / ERA5下载 | cdsapirc |
| CDSE | CDSE route / 使用该来源时 | cdse.json |

The helper uses hidden prompts, exclusive creation and 0600 mode outside the repository. The runner sets NETRC and CDSAPI_RC without exposing values. CDSE may require MFA; provider access and accepted terms need independent checks.
账户在本机隐藏输入，私密文件权限0600，不进入仓库。执行器只传文件位置。CDSE可能需要MFA，不能承诺所有账户都可密码自动化。CDS条款需用户在数据页面接受。

Use only the user's configured network proxy. Do not bake localhost proxies into code; SSH, WSL and remote-server localhost refer to different hosts.
代理由用户当前环境决定，不硬编码端口，SSH、WSL与远程服务器的localhost含义不同。
