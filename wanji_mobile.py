import streamlit as st
import datetime
import json
import os
import uuid
import pandas as pd
import matplotlib.pyplot as plt

# ====================
# 页面配置 (手机端适配)
# ====================
st.set_page_config(
    page_title="万基 WanJi Pro",
    page_icon="💧",
    layout="centered",  # 手机端适合居中布局
    initial_sidebar_state="collapsed"
)

# 自定义 CSS 让界面更像 App
st.markdown("""
    <style>
    .stButton>button {
        width: 100%;
        border-radius: 20px;
        height: 50px;
        font-weight: bold;
    }
    .big-font {
        font-size: 20px !important;
        font-weight: bold;
    }
    </style>
    """, unsafe_allow_html=True)

DATA_FILE = "wanji_mobile_data.json"


# ====================
# 数据逻辑层 (保持不变)
# ====================
class DataManager:
    def __init__(self):
        self.data = self.load_data()

    def load_data(self):
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}

    def save_data(self):
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=4)

    def add_detail(self, date_str, category, amount, item_name=""):
        if date_str not in self.data:
            self.data[date_str] = {"records": [], "weight": 60.0}
        record = {
            "id": str(uuid.uuid4()),
            "time": datetime.datetime.now().strftime("%H:%M"),
            "category": category,
            "amount": amount,
            "item_name": item_name
        }
        self.data[date_str]["records"].append(record)
        self.save_data()

    def delete_record(self, date_str, record_id):
        if date_str in self.data:
            self.data[date_str]["records"] = [r for r in self.data[date_str]["records"] if r["id"] != record_id]
            self.save_data()

    def get_summary(self, date_str):
        if date_str not in self.data:
            return {"water": 0, "urine": 0, "stool": 0, "urine_count": 0, "weight": 0}
        records = self.data[date_str]["records"]
        summary = {"water": 0, "urine": 0, "stool": 0, "urine_count": 0, "weight": self.data[date_str].get("weight", 0)}
        for r in records:
            if r["category"] == "water":
                summary["water"] += r["amount"]
            elif r["category"] == "urine":
                summary["urine"] += r["amount"]
                summary["urine_count"] += 1
            elif r["category"] == "stool":
                summary["stool"] += 1
        return summary

    def get_records_list(self, date_str):
        if date_str not in self.data: return []
        return sorted(self.data[date_str]["records"], key=lambda x: x["time"], reverse=True)


db = DataManager()
current_date = str(datetime.date.today())

# ====================
# 手机端 UI 界面
# ====================
st.title("💧 万基 WanJi Pro")
st.caption(f"📅 {current_date} | 智能体液管理系统")

# --- 1. 顶部数据卡片 ---
summary = db.get_summary(current_date)
balance = summary['water'] - (summary['urine'] + 500)

col1, col2, col3 = st.columns(3)
col1.metric("饮水", f"{summary['water']} ml", delta_color="normal")
col2.metric("尿量", f"{summary['urine']} ml", delta_color="inverse")
col3.metric("平衡", f"{balance} ml", delta=None, help="摄入 - (尿量+500ml)")

# --- 2. 快速录入区 (折叠面板) ---
with st.expander("➕ 点击新增记录", expanded=True):
    tab1, tab2, tab3, tab4 = st.tabs(["💧 饮水", "🚽 排尿", "💩 其他", "⚖️ 体重"])

    with tab1:
        w_amount = st.number_input("饮水量 (ml)", min_value=0, step=50, value=200, key="w_in")
        if st.button("记录饮水", type="primary"):
            db.add_detail(current_date, "water", w_amount)
            st.success("已记录饮水！")
            st.rerun()

    with tab2:
        u_amount = st.number_input("排尿量 (ml)", min_value=0, step=50, value=300, key="u_in")
        if st.button("记录排尿"):
            db.add_detail(current_date, "urine", u_amount)
            st.success("已记录排尿！")
            st.rerun()

    with tab3:
        col_a, col_b = st.columns(2)
        if col_a.button("💩 记录大便"):
            db.add_detail(current_date, "stool", 1, "正常")
            st.success("已记录大便！")
            st.rerun()

        food_txt = st.text_input("🍱 吃了什么？")
        if st.button("记录饮食"):
            if food_txt:
                db.add_detail(current_date, "food", 0, food_txt)
                st.success("已记录饮食！")
                st.rerun()

    with tab4:
        weight_in = st.number_input("今日体重 (kg)", value=60.0, step=0.1)
        if st.button("更新体重"):
            if date_str not in db.data: db.data[current_date] = {"records": [], "weight": 60.0}
            db.data[current_date]["weight"] = weight_in
            db.save_data()
            st.success("体重已更新")
            st.rerun()

# --- 3. 图表分析 ---
st.markdown("### 📈 七日趋势")
# 准备图表数据
dates = []
waters = []
urines = []
today = datetime.date.today()
for i in range(6, -1, -1):
    d_obj = today - datetime.timedelta(days=i)
    d_str = str(d_obj)
    dates.append(d_obj.strftime("%m-%d"))
    s = db.get_summary(d_str)
    waters.append(s['water'])
    urines.append(s['urine'])

chart_data = pd.DataFrame({
    "日期": dates,
    "饮水": waters,
    "排尿": urines
})
# 使用 Streamlit 原生图表，在手机上交互更友好
st.line_chart(chart_data, x="日期", y=["饮水", "排尿"], color=["#00E5FF", "#00E676"])

# --- 4. 明细列表 ---
st.markdown("### 📜 今日明细")
records = db.get_records_list(current_date)

if not records:
    st.info("今日暂无记录，快去喝杯水吧！")
else:
    for r in records:
        c1, c2, c3, c4 = st.columns([2, 2, 3, 1])
        c1.text(r['time'])

        icon_map = {"water": "💧", "urine": "🚽", "stool": "💩", "food": "🍱"}
        cat_name = icon_map.get(r['category'], "") + r['category']
        c2.text(cat_name)

        val_str = f"{r['amount']} ml" if r['category'] in ['water', 'urine'] else r['item_name']
        if r['category'] == 'stool': val_str = "1次"
        c3.text(val_str)

        # 删除按钮
        if c4.button("✖️", key=r['id'], help="删除此条"):
            db.delete_record(current_date, r['id'])
            st.rerun()