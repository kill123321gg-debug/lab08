import sys
sys.path.insert(0, r"D:\智能应用系统设计\实验8 LangChain框架（2）\lab08\ai-agent")
import os
os.chdir(r"D:\智能应用系统设计\实验8 LangChain框架（2）\lab08\ai-agent")

print("=== 开始导入 ===")
try:
    import app_langchain
    print("=== 导入成功 ===")
except Exception as e:
    print(f"=== 导入错误: {e} ===")
    import traceback
    traceback.print_exc()

print("=== 脚本执行完成 ===")
