import time

print("同步演示")

def fetch(name, seconds):
    print(f"开始 {name}")
    time.sleep(seconds)          # 模拟一次耗时的网络请求
    print(f"完成 {name}")

start = time.time()
fetch("请求A", 2)
fetch("请求B", 2)
fetch("请求C", 2)
print(f"总耗时：{time.time() - start:.1f} 秒")


print("="*30)
print("异步演示")

import asyncio
async def fetch_2(name, seconds):
    print(f"开始 {name}")
    await asyncio.sleep(seconds)
    # time.sleep(seconds)   # 注意：不能在异步函数中使用同步函数
    print(f"完成 {name}")

async def main():
    start = time.time()
    await fetch_2("请求A", 2)
    await fetch_2("请求B", 2)
    await fetch_2("请求C", 2)
    print(f"总耗时：{time.time() - start:.1f} 秒")


# 掌握
"""
    如何实现异步：
        1- 需要使用async关键词定义函数
        2- 调用异步函数需要在前面加上await关键词
        3- 可以通过asyncio.gather将多个任务打包到一起，实现真正意义上的并行执行
        注意：不能在异步函数中使用同步函数，time.sleep(seconds)它是同步的，需要替换成 await asyncio.sleep(seconds)
"""
async def main_2():
    start = time.time()

    # 多个任务同时执行
    await asyncio.gather(
        fetch_2("请求A", 2),
        fetch_2("请求B", 2),
        fetch_2("请求C", 2)
    )
    print(f"总耗时：{time.time() - start:.1f} 秒")


print("=========异步中调用同步===============")

def heavy_sync_work(n):              # 一个阻塞的同步函数（模拟本地模型推理）
    print("同步重活开始……")
    time.sleep(2)                    # 故意阻塞 2 秒
    print("同步重活结束")
    return n * n

async def main_3():
    loop = asyncio.get_running_loop()
    # 将同步函数包装成异步的形式
    # 参数解释：第一个参数是线程池，None表示使用默认的线程池；第二个参数是同步函数名称；第三个参数是同步函数需要的参数
    result = await loop.run_in_executor(None, heavy_sync_work, 10)
    print(f"执行结果：{result}")

if __name__ == '__main__':
    # 整个异步的总入口
    # asyncio.run(main())
    asyncio.run(main_3())

