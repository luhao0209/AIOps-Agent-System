import subprocess
import requests
from langchain_core.tools import tool

# 这里的 @tool 就是给大模型看的“说明书标记”
@tool
def run_local_shell(command: str) -> str:
    """
    执行本地 Linux 系统的 Shell 命令并返回结果。
    当你需要排查进程（top, ps）、内存（free）、磁盘（df）等系统层面的问题时，使用此工具。
    参数 command 应该是合法的 linux 命令字符串。
    """
    try:
        print(f"🔧 [Tool调用] 正在执行命令: {command}")
        # subprocess 用于在 Python 里执行系统命令
        result = subprocess.run(
            command, 
            shell=True, 
            capture_output=True, 
            text=True, 
            timeout=5
        )
        # 如果有正常输出就返回正常输出，否则返回错误信息
        return result.stdout if result.stdout else result.stderr
    except Exception as e:
        return f"执行出错: {str(e)}"

@tool
def query_prometheus(promql: str) -> str:
    """
    使用 PromQL 语句查询 Prometheus 监控系统的数据。
    当你需要获取 CPU使用率（system_cpu_usage_percent）、内存、网络等具体的监控指标数值时，使用此工具。
    参数 promql 必须是合法的 PromQL 查询语句。
    """
    try:
        print(f"🔧 [Tool调用] 正在查询Prometheus: {promql}")
        # 访问我们本地运行的 Prometheus 容器的 API 接口
        response = requests.get(
            "http://127.0.0.1:9090/api/v1/query",
            params={"query": promql},
            timeout=5
        )
        # 将 JSON 结果转化为纯文本字符串，方便大模型阅读
        return str(response.json())
    except Exception as e:
        return f"查询出错: {str(e)}"

@tool
def kill_process_by_pid(pid: str) -> str:
    """
    当你明确发现是异常的压测进程导致故障时，调用此工具终止它。
    参数: pid (字符串格式，要终止的进程ID)
    """
    # 1. 基础校验：防止 LLM 乱传参数
    if not pid.isdigit():
        return "❌ 错误：PID 必须是纯数字"

    try:
        # 2. 查明正身：执行前先看看这个 PID 到底是个什么程序
        check_cmd = f"ps -p {pid} -o comm="
        p_name = subprocess.check_output(check_cmd, shell=True, text=True).strip()

        if not p_name:
            return f"❌ 找不到 PID 为 {pid} 的进程，它可能已经跑路了。"

        # 3. 🚨 核心护城河：白名单机制！
        # 只允许 AI 自动杀掉这些名字的进程，其他的只准看不准动
        # 只要进程名是这些完全匹配的，或者是以 stress-ng 开头的，都允许杀掉
        if p_name == "stress" or p_name.startswith("stress-ng"):
            pass # 允许执行
        else:
            return f"⚠️ 拒绝执行安全拦截：进程 [{p_name}] 不在自愈白名单内，请人工介入！"

        # 4. 执行斩首
        kill_cmd = f"kill -9 {pid}"
        subprocess.run(kill_cmd, shell=True)
        return f"✅ 自愈成功！已强行终止异常进程 {p_name} (PID: {pid})，系统正在恢复。"

    except Exception as e:
        return f"❌ 终止进程时发生意外错误: {str(e)}"    

# 下面是供我们自己测试用的代码（大模型调用时不会执行这段）
if __name__ == "__main__":
    print("=== 测试 Shell 工具 ===")
    print(run_local_shell.invoke("uptime"))
    
    print("\n=== 测试 Prometheus 工具 ===")
    # 测试查询我们自定义的 CPU 指标
    print(query_prometheus.invoke("system_cpu_usage_percent"))
