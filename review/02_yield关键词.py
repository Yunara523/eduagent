
def func():
    for i in range(5):
        print("开始生成。。。")
        # 建立与数据库的连接

        yield i # 使用连接操作数据库

        # pymysql 增加、删除、修改，手动提交事务
        # 操作完，可以提交事务、关闭连接
        print("结束生成。。。")


import asyncio
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan():
    print("【启动】加载模型 / 建立数据库连接")
    yield                              # yield 之前 = 启动逻辑；之后 = 关闭逻辑
    print("【关闭】释放资源 / 清理缓存")

async def main():
    async with lifespan():
        print("应用运行中，处理请求……")

if __name__ == '__main__':
    # gen_obj = func()
    # print(next(gen_obj))
    # print(next(gen_obj))

    asyncio.run(main())