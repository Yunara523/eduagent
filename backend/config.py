from functools import lru_cache
from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    # ================== PGSQL配置 ==================
    db_host:str = "localhost"
    db_port:int = 5433
    db_name:str = "eduagent"
    db_user:str
    db_password:str

    @property
    def database_url(self):
        # 格式： 数据库产品名称+Python开源包名称://user:pwd@host:port/databasename
        return f"postgresql+asyncpg://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"

    # ── Milvus 向量库 ──
    milvus_host: str = "localhost"
    milvus_port: int = 19531  # 本机 19530 已占用，隔离到 19531

    # ── 大模型（DeepSeek）──
    deepseek_api_key: str  # 必填：DeepSeek 的 API Key
    deepseek_base_url: str = "https://api.deepseek.com/v1"  # DeepSeek 接口地址
    deepseek_model_chat: str = "deepseek-chat"  # 对话模型名
    deepseek_model_coder: str = "deepseek-coder"  # 代码模型名

    # ── 本地模型权重路径 ──
    reranker_model_path: str = "./models/reranker/bge-reranker-large"  # 精排模型
    classifier_model_path: str = "./models/classifier/all-MiniLM-L6-v2"  # 意图分类模型
    bge_m3_model_path: str = "./models/embedding/bge-m3"  # 嵌入模型
    finetuned_classifier_path: str = "models/my_minilm"   # 训练后的MiniLM模型

    # ── JWT 认证 ──
    jwt_secret_key: str  # 必填：签发登录令牌用的密钥
    jwt_algorithm: str = "HS256"  # 签名算法
    jwt_access_token_expire_minutes: int = 10080  # 令牌有效期（分钟）

    # ── MCP Server 地址（第五章用）──
    kb_mcp_server_url: str = "http://localhost:8000/mcp/kb"
    web_search_mcp_url: str = "http://localhost:8000/mcp/web-search"

    # ── Web 搜索（Tavily 可选；留空则自动用免费的 DuckDuckGo）──
    tavily_api_key: str = ""

    # ── 应用基础配置 ──
    app_env: str = "local"  # 运行环境标识
    app_debug: bool = False  # 是否调试模式
    app_host: str = "0.0.0.0"  # 监听地址
    app_port: int = 8000  # 监听端口
    log_level: str = "INFO"  # 日志级别
    default_tenant_id: str = "tenant_default"  # 多租户默认值

    # ── MiniLM模型训练配置 ──
    data_path:str   # 模型训练的样本数据位置
    model_output_dir:str    # 训练好的模型存储路径

    class Config:
        """
            注意事项：
                1- 类的名称必须叫Config
                2- 该类必须在 BaseSettings子类 的里面
                3- Config类中的属性名称不能随便瞎写，来自BaseSettings里面的477行
        """
        env_file = Path(__file__).parent.parent / ".env.local" # 类对应的配置文件名称
        env_file_encoding = "UTF-8" # 配置文件的编码方式
        case_sensitive = False  # 是否是对大小写敏感。False：不敏感，也就是A和a是同一个
        extra = "ignore"    # 如果配置文件中出现了配置类中没有的参数怎么办。

# 单例模式：节约资源
@lru_cache()                             # 缓存：保证 get_settings() 只创建一次 Settings、只读一次文件
def get_settings() -> Settings:
    """获取全局唯一的配置对象。任何模块要用配置，都调用这个函数。"""
    return Settings()                    # 首次调用时创建实例；之后每次都返回同一个缓存对象


if __name__ == '__main__':
    s = get_settings()
    print("db_host:", s.db_host)
    print("db_port:", s.db_port)
    print("database_url:", s.database_url)
    print("default_tenant_id:", s.default_tenant_id)
    print("两次 get_settings 是同一对象(lru_cache):", get_settings() is get_settings())
