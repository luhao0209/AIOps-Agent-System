from fastapi import FastAPI, Request
import uvicorn
import json

app = FastAPI()

@app.post("/")
async def receive_webhook(request: Request):
    payload = await request.json()
    
    print("\n" + "="*50)
    print("🚀 [里程碑 1] 成功接收到 Alertmanager 告警通知！")
    print("="*50)
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    print("="*50 + "\n")
    
    return {"status": "success"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5001)
