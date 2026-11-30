"""环境变量配置。所有变量以 COMPANION_ 或 LIVEKIT_ 开头，见 .env.example。"""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from companion.paths import ENV_FILE, LLM_ROUTING_PATH


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # 部署环境标签。**只影响以 prod 为条件的启动检查**，不决定连哪个库、哪个 Redis——
    # 本地开发同样连线上的库与 Redis（同一份数据、同一份会话锁），所以这个值在本地也是 dev
    # 并不意味着"用的是本地基础设施"。基础设施是哪个，看 COMPANION_DB_* 与 COMPANION_REDIS_URL。
    companion_env: str = "dev"
    companion_log_level: str = "INFO"

    companion_llm_routing_path: Path = Field(default=LLM_ROUTING_PATH)
    companion_llm_api_base: str = ""
    companion_llm_api_key: str = ""
    # 高德 Web 服务 key；只从服务端环境读取，不进入提示词、日志或数据库。
    amap_key: str = ""

    livekit_url: str = ""
    livekit_api_key: str = ""
    livekit_api_secret: str = ""

    # RTC 线路（provider）。建会话时定、随 grant 下发，客户端只照着分发
    # （companion-agent/docs 或 Android docs/companion-rtc-provider-switching.md §2）。
    # 环境变量是 COMPANION_RTC_PROVIDER——**别复用 COMPANION_VOICE_PROVIDER**，
    # 那个早就存在且含义不同：ASR/TTS 语音栈的供应商（生产上=volcengine），
    # 撞名会让 .env 里的 volcengine 把 RTC 会话创建整个打死。
    # 目前唯一可用取值是 livekit；容灾线路 volcengine 的 RTC 实现尚未接入（P1），
    # 配置成它会在建会话时报错而不是静默降级——没有实现可降级，配错必须显式暴露。
    companion_rtc_provider: str = "livekit"

    companion_token_ttl_sec: int = 600

    # 身份验证：redis_token（生产，读 Java 登录态）或 allow_all（仅 dev）。D §4、A §5.5
    companion_auth_verifier: str = "allow_all"
    auth_redis_url: str = ""
    # 新聊天栈的存储。目标库是 Postgres（表前缀 ca_），例如 postgresql+psycopg://user:pass@host/db；
    # companion_mysql_url 是旧的 MySQL 测试库，只在没配 Postgres 时使用。Redis 共用，键前缀 ca:。
    companion_database_url: str = ""
    # 也可以不给整串，而是分开给各部分（密码里有 @ : / 等字符时更安全，由代码负责转义）。
    # 整串 companion_database_url 优先；分开给时 host 与 name 必填。
    companion_db_host: str = ""
    companion_db_port: int = 5432
    companion_db_name: str = ""
    companion_db_user: str = ""
    companion_db_password: str = ""
    companion_mysql_url: str = ""
    companion_redis_url: str = ""
    # 大脑对话线程的 checkpoint（LangGraph AsyncPostgresSaver，psycopg 连接串）。
    # 留空时从 companion_database_url 推导；两者都没有则大脑无状态（每轮只看本轮输入，仅用于测试）。
    companion_checkpoint_url: str = ""
    # 质检数据（模型调用、语音回合）保留多少天，到期由后台任务删除（含音频对象）。
    companion_qa_retention_days: int = 90
    # 质检记录总开关。关闭后所有写入点（模型调用追踪、回合汇总、语音识别与 TTS 记录）都不再写；
    # 已有的数据仍按保留期限清理、账号注销仍会删除。打开后，正文是否保存仍取决于用户自己的同意。
    companion_qa_enabled: bool = True
    # 单个语音 worker 进程最多同时接多少个房间（0 = 不限，沿用 LiveKit 默认的按 CPU 判断，对我们等于没限）。
    # 每个房间是独立进程、各占一份数据库连接池（峰值 6 条），所以这个数要和库的连接数预算一起算。
    # 总容量 = 这个数 × worker 进程数。
    companion_voice_max_rooms: int = 5
    # 语音 worker 自己的健康检查 HTTP 端口。LiveKit 的 WorkerOptions 在生产模式默认 8081，
    # 和 companion.serve 的默认端口相同：两个进程在同一台机器上部署时，后起的那个绑不上就退出
    # （[Errno 98] address already in use，日志里看不出是端口冲突）。
    companion_voice_worker_port: int = 8082
    # 后台循环（记忆写入、提醒、主动开口、清理）跟着 API 进程一起跑。
    # 多副本时**只在一个副本上打开**；其余关掉，否则同一条提醒会被每个副本扫到（有去重，但白费扫描）。
    # 也可以继续用 `python -m companion.worker_jobs` 单独跑，两者并存不会重复发。
    companion_jobs_in_api: bool = True
    # 会话内压缩：未摘要的历史超过这么多 token 时，把较早的消息压成摘要，保留最近这么多条原文。
    companion_summary_trigger_tokens: int = 9000
    companion_summary_keep_messages: int = 20

    # ---- 语音端点判定（endpointing）灰度参数（D6 处置 §7-2，2026-11-30）----
    # 用户停顿多久后提交回合。生产曾写死 0.75s：对当前火山 ASR 链过激——框架 WARNING
    # 「transcript arrives after turn has been committed. consider raising min_delay」
    # 在 11-30 可见窗口出现 3 次，ooOB 会话第一个 ≥0.75s 停顿即提交、回复未出话即被
    # 紧随的 ASR final 掐掉（三回合 said=''，整会话零语音）。
    # 仓库默认 1.0s（灰度起点）；第二档 1.2 用环境变量给，不改代码。回滚=把本值设回
    # 0.75。**生效方式**：settings 在 worker 进程 import 时构造一次，房间 job 进程由
    # forkserver 从 worker 派生、继承已构造的对象——所以改环境变量必须重启
    # companion-voice worker 才吃到新值（重启=部署动作，需要单独授权；见交接文档）。
    # 取值必须 < max_delay，装配处会夹住并 WARNING（min≥max 在框架侧行为未定义）。
    companion_voice_endpointing_min_delay: float = 1.0
    companion_voice_endpointing_max_delay: float = 4.0

    @property
    def database_url(self) -> str:
        if self.companion_database_url:
            return self.companion_database_url
        if self.companion_db_host and self.companion_db_name:
            from companion.dburl import build_url

            return build_url(host=self.companion_db_host, port=self.companion_db_port,
                             database=self.companion_db_name, user=self.companion_db_user,
                             password=self.companion_db_password).render_as_string(hide_password=False)
        return self.companion_mysql_url

    @property
    def checkpoint_url(self) -> str:
        """psycopg 连接串：去掉 SQLAlchemy 的驱动后缀。只有 Postgres 才能用作 checkpoint。"""
        from companion.dburl import to_psycopg_conninfo

        url = self.companion_checkpoint_url or self.companion_database_url or (
            self.database_url if self.companion_db_host else "")
        if not url.startswith(("postgresql", "postgres")):
            return ""
        return to_psycopg_conninfo(url)

    # 对象存储：火山引擎 TOS（S3 兼容），与 job-come 同一个区域与接口（上传图片、解题附件）
    tos_endpoint: str = ""
    tos_region: str = "cn-beijing"
    tos_bucket: str = ""
    tos_access_key: str = ""
    tos_secret_key: str = ""
    # 桶内前缀：生产 companion/，测试 companion-test/（与 job-come 共用同一个桶）
    tos_key_prefix: str = "companion/"
    # 运营接口（形象上下线）的管理令牌。为空 = 这些接口关闭，不留默认口令。
    companion_admin_token: str = ""

    # ---- 二次元头像生成（avatar_gen，Android 契约 2026-11-24-anime-avatar-mvp.md）----
    # provider 选型。目前只有 fake（确定性轻量变换，出图不是模型图）；真实模型
    # （OpenRAIL 动漫检查点系）的挂载点在 service/avatar_gen/providers.py——配成别的
    # 取值会在启动时报错而不是静默退回 fake，实现没接好之前不许假装能出图。
    companion_avatar_gen_provider: str = "fake"
    # 每日生成配额：滚动 24h 窗口按**尝试**计数（provider 失败的尝试也计——否则连续
    # 失败可以无限重试打穿配额）。超了返回 429，端侧翻成「配额」话术。
    companion_avatar_gen_daily_quota: int = 10
    # 源图存活上限（小时）。隐私口径（写进端侧生成页文案）：**源图在服务端存活不超过
    # 24h**。代码把本值夹到 24h 以内、默认 20h 给 sweep 轮询留余量——只允许往短调。
    companion_avatar_source_ttl_hours: int = 20


settings = Settings()
