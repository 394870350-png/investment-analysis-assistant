from openai import OpenAI
from dotenv import load_dotenv
import os
import time
import logging
import csv
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

# ========== 1. 环境变量加载 ==========
load_dotenv()
LLM_API_KEY = os.getenv("SILICONFLOW_API_KEY")
if not LLM_API_KEY:
    raise ValueError("请在 .env 文件中设置 SILICONFLOW_API_KEY")

# ========== 2. 创建 OpenAI 客户端 ==========
client = OpenAI(
    api_key=LLM_API_KEY,
    base_url="https://api.siliconflow.cn/v1"
)

# ========== 3. 配置日志 ==========
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("analysis.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ========== 4. 带重试的 API 调用 ==========
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((Exception)),
    reraise=True
)
def call_llm(client, model, messages):
    return client.chat.completions.create(model=model, messages=messages, temperature=0.1)

# ========== 5. 读取项目文件 ==========
input_file = "batch_projects.txt"   # 改为你的输入文件名
if not os.path.exists(input_file):
    logger.error(f"找不到 {input_file} 文件")
    exit(1)

with open(input_file, "r", encoding="utf-8") as f:
    lines = f.readlines()

results = []
total = len([line for line in lines if line.strip() and "|" in line])
logger.info(f"开始分析，共 {total} 个项目")

for idx, line in enumerate(lines, 1):
    line = line.strip()
    if not line or "|" not in line:
        continue
    name, desc = line.split("|", 1)
    
    logger.info(f"正在分析 ({idx}/{total}): {name}")
    
    # 提示词：强制输出单一风险类别和简述（只输出一次）
    prompt = f"""输出{name}的最大投资风险，严格遵循以下格式，不要输出多余内容：
风险类别：[市场风险/技术风险/合规风险/团队风险/其他]
风险简述：一句话解释具体风险原因。
注意：只输出最重要的一项风险，不要列举多个。
项目简介：{desc}"""
    
    try:
        response = call_llm(client, "deepseek-ai/DeepSeek-V3", [{"role": "user", "content": prompt}])
        risk_output = response.choices[0].message.content
        logger.info(f"成功: {name}")
    except Exception as e:
        risk_output = f"分析失败: {str(e)}"
        logger.error(f"失败: {name} - {str(e)}")
    
    # 将结果存入列表（每个项目只一条）
    results.append({
        "项目名称": name,
        "风险分析": risk_output
    })
    
    # 打印到控制台（可选）
    print(f"{name}:\n{risk_output}\n")
    
    # 限流
    time.sleep(1)

# ========== 6. 保存为 CSV 文件 ==========
csv_file = "analysis_results.csv"
with open(csv_file, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["项目名称", "风险分析"])
    writer.writeheader()
    writer.writerows(results)

logger.info(f"分析完成，结果已保存到 {csv_file}")
print(f"\n分析完成，结果已保存到 {csv_file}")