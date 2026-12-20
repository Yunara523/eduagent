# ctrl+alt+M：将代码抽取为方法
def demo01():
    details = None
    details = {"a": 1111}
    result = details or {}
    print(result)


if __name__ == '__main__':
    demo01()