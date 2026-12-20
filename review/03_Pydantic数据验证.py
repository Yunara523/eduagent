from pydantic import BaseModel

class Student(BaseModel):
    name: str          # 字符串
    age: int           # 整数

# 用关键字参数创建实例
s = Student(name="小明", age=18)
# s = Student(name="小明", age="18")
# s = Student(name="小明", age="十八")    # 错误的演示
print(s.name)          # 小明
print(s.age)           # 18
print(type(s.age))
print(s)               # name='小明' age=18

print("-"*30)

from pydantic import BaseModel, Field

class UserProfile(BaseModel):
    # description作用：调用大模型的时候，会发挥作用，告诉大模型该字段的含义

    name:  str = Field(description="用户姓名")            # 必填：没有默认值
    # name:  str = Field(...,description="用户姓名")            # 必填：没有默认值
    phone: str = Field(default="", description="手机号")  # 可选：有默认值 ""
    age:   int = Field(default=18, description="年龄")    # 可选：默认 18

u = UserProfile(name="张三",phone="110",age=20)
# u = UserProfile(name="张三")
# u = UserProfile(phone="110",age=20)
print(u)


print("="*30)

from pydantic import BaseModel, Field

class Article(BaseModel):
    title: str  = Field(description="标题")
    # default_factory=list：每个实例对象，各自用各自的列表，相互之间不影响
    tags:  list[str] = Field(default_factory=list, description="标签列表")  # 正确写法

a = Article(title="Python 入门",tags=["11","22"])
b = Article(title="Python 入门",tags=["x","y"])
print(b.tags)

print("*"*30)
from pydantic import BaseModel, Field

class EducationItem(BaseModel):
    school: str = Field(description="学校名称")
    major:  str = Field(description="专业名称")

class Resume(BaseModel):
    name:      str                = Field(description="姓名")
    education: list[EducationItem] = Field(default_factory=list)  # 教育经历列表

# 创建时，嵌套部分可以直接用字典，Pydantic 会自动转成对应的子模型
resume = Resume(
    name="小明",
    education=[
        {"school": "清华大学", "major": "计算机"},
        {"school": "北京大学", "major": "软件工程"},
    ],
)

print(resume.name)                    # 小明
print(resume.education[0].school)     # 清华大学  ← 注意：已经是 EducationItem 对象了
print(type(resume.education[0]))      # <class '__main__.EducationItem'>


print("+"*30)
from pydantic import BaseModel, Field

class Student(BaseModel):
    name: str = Field(description="姓名")
    age:  int = Field(default=18, description="年龄")

s = Student(name="安琪拉", age=20)
print(s)
print(s.model_dump(), type(s.model_dump())) # model_dump：将 类的实例对象 -> 字典

my_dict = {'name': '安琪拉', 'age': 110}   # 字典 通过**解包，转成 类的实例对象
s2 = Student(**my_dict)
print(s2)


print("enum枚举类"*30)
from enum import Enum

class InterviewStage(str, Enum):       # 继承 str，取值就是字符串
    WARMUP    = "warmup"
    TECH_BASE = "tech_base"
    PROJECT   = "project"
    CLOSING   = "closing"
    FINISHED  = "finished"

print(InterviewStage.WARMUP)           # InterviewStage.WARMUP
print(InterviewStage.WARMUP.value)     # warmup


print("配置类"*30)
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    db_host: str = "localhost"
    db_port: int = 5433              # 会自动把环境变量里的字符串转成 int

settings = Settings()
print(settings.db_host, settings.db_port)
