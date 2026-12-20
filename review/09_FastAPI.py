import asyncio
import json

import uvicorn
from fastapi import FastAPI,UploadFile,File
from pydantic import BaseModel,Field
from sse_starlette.sse import EventSourceResponse   # SSE流式输出

app = FastAPI(title="EduAgent Demo")

@app.get("/health")
async def health_check():
    return {"status": "ok"}

# 请求约束类
class LoginRequest(BaseModel):
    # Field中3个点写不写都行，都表示必填
    username:str = Field(description="用户名")
    passward:str = Field(description="密码")

# 响应约束类
class TokenResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    role:         str

@app.post("/login",response_model=TokenResponse)
async def login(req: LoginRequest):
    if req.username=="zhangsan" and req.passward=="123456":
        return TokenResponse(access_token="666", token_type="bearer", role="admin")

    # 自动会将字典转成TokenResponse
    return {"access_token":"","token_type":"","role":"guest"}

# 访问 GET /func1/abc-123 → review_id 自动等于 "abc-123"
@app.get("/func1/{review_id}")
async def func1(review_id: str):
    return {"review_id": review_id, "status": "completed"}

# 访问 GET /func2?page=2&size=20 → page=2, size=20
# 不传则用默认值 page=1, size=10
@app.get("/func2")
async def func2(page: int = 1, size: int = 10):
    return {"page": page, "size": size}


# 文件上传
@app.post("/upload",status_code=202)
async def upload(my_file:UploadFile=File(...)):
    content = await my_file.read()  # 以字节bytes的形式读取文件内容
    return {"file_name":my_file.filename,"length":len(content)}


# SSE流式输出演示
@app.post("/chat/stream")
async def chat():
    async def print_content():
        content = "装饰器是一种包装函数的语法。"

        for char in content:
            await asyncio.sleep(1)
            # 一个字一个字往外输出
            # ensure_ascii=False：用原文进行展示返回，不进行编码处理
            yield {"data": json.dumps({"type":"token","content":char},ensure_ascii=False)}

        # 内容输出完以后，记得告诉前端输出完毕
        yield {"data": json.dumps({"type": "token", "content":"done"},ensure_ascii=False)}

    return EventSourceResponse(print_content())


if __name__ == '__main__':
    uvicorn.run(app=app, host="127.0.0.1", port=8001)