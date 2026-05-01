import streamlit as st
from openai import OpenAI
import requests

# ---------- 配置 ----------
# 硅基流动 API Key（替换成你自己的）
LLM_API_KEY = "sk-cgvkskivckexhoojrnmqairwkwvfmtgkesqdaqkawstsptao"
# SerpAPI Key（可选，如果不用搜索可以留空或注释掉）
SEARCH_API_KEY = "e2046cf1e295462f2b290c85850c1d70518af1cf28c9a1d6666a705038024e86"   # 如果没有，可以不用搜索

st.set_page_config(page_title="投资分析助手", page_icon="📊")
st.title("📈 投资分析助手")
st.write("上传包含项目信息的 `projects.txt` 文件，系统将自动分析每个项目的投资风险。")

# ---------- 搜索函数（可选） ----------
def search_company(query):
    if not SEARCH_API_KEY or SEARCH_API_KEY == "你的SerpAPI_Key":
        return "未启用联网搜索"
    url = "https://serpapi.com/search"
    params = {"q": query, "api_key": SEARCH_API_KEY, "hl": "zh-cn", "gl": "cn"}
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        if "organic_results" in data:
            results = []
            for r in data["organic_results"][:2]:
                title = r.get("title", "")
                link = r.get("link", "")
                results.append(f"{title} - {link}")
            return "\n".join(results) if results else "未找到相关结果"
        else:
            return "未找到相关结果"
    except:
        return "搜索失败"

# ---------- 文件上传 ----------
uploaded_file = st.file_uploader("选择 projects.txt 文件", type=["txt"])

if uploaded_file is not None:
    content = uploaded_file.read().decode("utf-8")
    st.subheader("文件内容预览")
    st.text_area("", content, height=150)
    
    # 解析项目
    lines = content.strip().split("\n")
    projects = []
    for line in lines:
        if "|" in line:
            name, desc = line.split("|", 1)
            projects.append({"name": name.strip(), "desc": desc.strip()})
    
    if projects:
        st.success(f"成功解析 {len(projects)} 个项目")
        
        # 是否启用联网搜索
        enable_search = st.checkbox("启用联网搜索（获取最新动态）", value=False)
        
        # 分析按钮
        if st.button("开始分析"):
            # 初始化 OpenAI 客户端
            client = OpenAI(api_key=LLM_API_KEY, base_url="https://api.siliconflow.cn/v1")
            
            results = []
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            for i, p in enumerate(projects):
                status_text.text(f"正在分析：{p['name']}...")
                
                # 可选：联网搜索
                search_context = ""
                if enable_search and SEARCH_API_KEY and SEARCH_API_KEY != "你的SerpAPI_Key":
                    search_query = f"{p['name']} 融资 最新动态"
                    search_results = search_company(search_query)
                    if search_results and "未找到" not in search_results:
                        search_context = f"\n以下是从互联网搜索到的最新相关信息：\n{search_results}\n"
                
                prompt = f"""项目名称：{p['name']}
项目简介：{p['desc']}{search_context}
请基于以上信息，用一句话输出该项目的最大投资风险。不要解释。"""
                
                try:
                    response = client.chat.completions.create(
                        model="deepseek-ai/DeepSeek-V3",
                        messages=[{"role": "user", "content": prompt}],
                        timeout=30
                    )
                    risk = response.choices[0].message.content
                except Exception as e:
                    risk = f"分析失败：{str(e)}"
                
                results.append({"name": p['name'], "risk": risk})
                progress_bar.progress((i + 1) / len(projects))
            
            status_text.text("分析完成！")
            st.subheader("分析结果")
            for r in results:
                st.write(f"**{r['name']}**：{r['risk']}")
            
            # 提供下载结果按钮
            result_text = "\n".join([f"{r['name']}: {r['risk']}" for r in results])
            st.download_button("下载结果", result_text, file_name="analysis_results.txt")
    else:
        st.error("文件格式错误：每行应为 '项目名称|项目简介'")
else:
    st.info("请上传 projects.txt 文件开始分析")