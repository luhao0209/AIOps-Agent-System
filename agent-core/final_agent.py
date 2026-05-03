from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
import uvicorn
import json
import markdown
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate
from my_tools import run_local_shell, query_prometheus, kill_process_by_pid

llm = ChatOpenAI(
    api_key="sk-14e50087111f429aa128ab79dbe68da6",  # ！！！务必填入你的 API Key！！！
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1", 
    model="qwen-plus", 
    temperature=0.1
)

tools = [run_local_shell, query_prometheus,kill_process_by_pid]
prompt = ChatPromptTemplate.from_messages([
    ("system", "你是一个高级Linux系统SRE和监控排障专家。你会收到一串监控系统的告警信息。"
               "请务必隐式地使用你的工具来查明故障的根本原因。"
               "然后使用kill_process_by_pid终止被允许处理的进程"
               "最后直接输出一份简短、专业的故障诊断报告，不要解释你是如何调用工具的。"),
    ("human", "{input}"),
    ("placeholder", "{agent_scratchpad}"),
])

agent = create_tool_calling_agent(llm, tools, prompt)
agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=False) 

app = FastAPI()

# 🌟 新增核心逻辑 1：在内存中创建一个列表，用来存放最近的诊断记录
diagnostic_history = []

@app.post("/")
async def receive_webhook(request: Request):
    payload = await request.json()
    status = payload.get("status")
    
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    if status == "resolved":
        print(f"\n✅ [{current_time}] 系统指标已恢复正常，Agent 继续休眠。")
        # 将恢复记录插入到列表最前面
        diagnostic_history.insert(0, {
            "time": current_time, 
            "type": "resolved", 
            "content": "<p>系统指标已恢复正常，告警解除。</p>"
        })
        return {"status": "success"}
        
    alerts = payload.get("alerts", [])
    if not alerts:
        return {"status": "无可用告警信息"}
        
    alert_name = alerts[0].get("labels", {}).get("alertname", "")
    if alert_name.lower() == "watchdog":
        return {"status": "success", "message": "watchdog ignored"}
        
    print(f"\n🚨 [{current_time}] 发现真实系统异常！Agent 正在后台默默排查，请稍候...")
    
    alert_info = json.dumps(alerts[0].get("labels"), ensure_ascii=False)
    user_task = f"监控大盘发来告警，详情如下：{alert_info}。请帮我查明目前服务器的状态和原因。"
    
    # 执行排查
    result = agent_executor.invoke({"input": user_task})
    
    # 将 Markdown 格式的报告转换为 HTML
    html_report = markdown.markdown(result["output"])
    
    # 🌟 新增核心逻辑 2：将带有排查结果的 HTML 存入记录列表
    diagnostic_history.insert(0, {
        "time": current_time,
        "type": "firing",
        "content": html_report
    })
    
    # 防止撑爆内存，最多只保留最近的 10 条记录
    if len(diagnostic_history) > 10:
        diagnostic_history.pop()
        
    print("✅ 诊断完成，报告已生成至 Web 大屏。")
    return {"status": "success"}

# 🌟 新增核心逻辑 3：打造专属的 Web UI 路由
@app.get("/ui", response_class=HTMLResponse)
async def web_dashboard():
    # 这里写一段自带暗黑主题 CSS 的 HTML
    html_template = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>AIOps 智能诊断中心</title>
        <meta charset="utf-8">
        <meta http-equiv="refresh" content="15">
        <style>
            body { background-color: #1e1e1e; color: #d4d4d4; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; padding: 30px; max-width: 1000px; margin: 0 auto;}
            h1 { color: #569cd6; border-bottom: 2px solid #333; padding-bottom: 10px; }
            .card { background-color: #2d2d2d; border-left: 5px solid; padding: 20px; margin-bottom: 20px; border-radius: 4px; box-shadow: 0 4px 6px rgba(0,0,0,0.3); }
            .firing { border-left-color: #f14c4c; }
            .resolved { border-left-color: #89d185; }
            .header { font-size: 0.9em; color: #aaa; margin-bottom: 15px; border-bottom: 1px dashed #555; padding-bottom: 5px; }
            .content h1, .content h2, .content h3, .content h4 { color: #ce9178; margin-top: 0;}
            .content li { margin-bottom: 5px; }
            .empty { text-align: center; color: #888; margin-top: 50px; font-style: italic; }
        </style>
    </head>
    <body>
        <h1>📊 AIOps 实时诊断大屏</h1>
    """
    
    if not diagnostic_history:
        html_template += "<div class='empty'>暂无告警记录，系统运行平稳。制造一次故障来查看诊断报告吧！</div>"
    else:
        for item in diagnostic_history:
            css_class = "firing" if item["type"] == "firing" else "resolved"
            icon = "🚨 故障分析报告" if item["type"] == "firing" else "✅ 状态恢复"
            
            html_template += f"""
            <div class="card {css_class}">
                <div class="header"><strong>{icon}</strong> &nbsp;|&nbsp; 接收时间: {item['time']}</div>
                <div class="content">{item['content']}</div>
            </div>
            """
            
    html_template += "</body></html>"
    return html_template

if __name__ == "__main__":
    print("🚀 Agent 服务启动成功！")
    print("📡 告警接收端: http://0.0.0.0:5001/")
    print("🖥️  Web 可视化大屏: http://你的公网IP:5001/ui")
    uvicorn.run(app, host="0.0.0.0", port=5001)
