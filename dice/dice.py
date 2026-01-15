import streamlit as st
import random
import sqlite3
import pandas as pd

st.title("サイコロアプリ")

conn = sqlite3.connect("dice.db")
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS dice_history(
    id INTEGER PRIMARY KEY AUTOINCREMENT, 
    dicename TEXT,
    roll INTEGER,
    total INTEGER, average REAL
)
""")
c.execute("""
CREATE TABLE IF NOT EXISTS dice_presets(
    name TEXT PRIMARY KEY,
    minn INTEGER, maxx INTEGER, roll INTEGER
)
""")
conn.commit()

c.execute("SELECT name FROM dice_presets")
preset_names = [row[0] for row in c.fetchall()]

st.subheader("設定")

use_random = st.checkbox("ランダムセレクトモードを使用する")
delete_mode = st.checkbox("設定の削除")

if delete_mode:
    target_to_delete = st.selectbox("削除する設定を選択", [""] + preset_names)
    if st.button("選択した設定を削除する", type="secondary"):
        if target_to_delete != "":
            c.execute("DELETE FROM dice_presets WHERE name = ?", (target_to_delete,))
            conn.commit()
            st.success(f"'{target_to_delete}' を削除しました")
            st.rerun()
    st.divider()

dice_params_list = []
labels = ["A", "B", "C", "D", "E"]

if not use_random:
    selected_name = st.selectbox("保存したサイコロを使用", [""] + preset_names)
    dmin, dmax, droll = 1, 6, 1
    input_name = ""
    if selected_name != "":
        c.execute("SELECT minn, maxx, roll FROM dice_presets WHERE name = ?", (selected_name,))
        res = c.fetchone()
        if res:
            dmin, dmax, droll = res
            input_name = selected_name

    name = st.text_input("名前", value=input_name)
    minn = st.number_input("最小値", value=dmin)
    maxx = st.number_input("最大値", value=dmax)
    roll = st.number_input("基本回数", value=droll, min_value=1)
    
    use_rep_single = st.checkbox("ループ率を設定する", key="rep_s")
    repeat = 0
    if use_rep_single:
        repeat = st.number_input("ループ率(%)", value=0, min_value=0, max_value=100)
    
    chosen_main_data = {"label": "通常", "name": name, "min": minn, "max": maxx, "roll": roll, "repeat": repeat}
    dice_params_list = chosen_main_data

else:
    random_set_name = st.text_input("ランダムセレクトの名前", value="ランダムセレクト")
    num_dice = st.number_input("抽選対象の数", min_value=2, max_value=5, value=2)
    current_start = 1
    random_list = []
    
    for i in range(num_dice):
        label = labels[i]
        is_last = (i == num_dice - 1)
        st.divider()
        st.write(f"サイコロ {label}")
        
        p_name = st.selectbox(f"保存したサイコロを使用 ({label})", [""] + preset_names, key=f"sel_{label}")
        
        dmin, dmax, droll = 1, 6, 1
        input_name_random = ""
        
        if p_name != "":
            c.execute("SELECT minn, maxx, roll FROM dice_presets WHERE name = ?", (p_name,))
            res = c.fetchone()
            if res:
                dmin, dmax, droll = res
                input_name_random = p_name
                
                st.session_state[f"name_{label}"] = input_name_random
                st.session_state[f"min_{label}"] = dmin
                st.session_state[f"max_{label}"] = dmax
                st.session_state[f"roll_{label}"] = droll

        cur_name = st.text_input(f"サイコロ {label} の名前", key=f"name_{label}")
        randomin = st.number_input(f"{label}の最小値", value=1, key=f"min_{label}")
        randomax = st.number_input(f"{label}の最大値", value=6, key=f"max_{label}")
        randomroll = st.number_input(f"回数({label})", value=1, min_value=1, key=f"roll_{label}")
        
        if not is_last:
            r_end = st.number_input(f"{current_start}〜何番まで", value=min(current_start + 20, 99), min_value=current_start, max_value=99, key=f"re_{label}")
        else:
            r_end = st.number_input(f"{current_start}〜何番まで", value=100, disabled=True, key=f"re_{label}")
        
        use_rep_l = st.checkbox(f"ループ率を設定する ({label})", key=f"urep_{label}")
        cur_repeat = 0
        if use_rep_l:
            cur_repeat = st.number_input(f"ループ率(%) ({label})", value=0, min_value=0, max_value=100, key=f"rep_{label}")

        random_list.append({
            "label": label, "name": cur_name, "min": randomin, "max": randomax, "roll": randomroll, 
            "r_start": current_start, "r_end": r_end, "repeat": cur_repeat
        })
        current_start = r_end + 1
    dice_params_list = random_list

if st.button("サイコロを振る"):
    all_results = []
    
    if use_random:
        random_val = random.randint(1, 100)
        chosen_main = next((d for d in dice_params_list if d["r_start"] <= random_val <= d["r_end"]), None)
    else:
        chosen_main = dice_params_list

    if chosen_main:
        base_rolls = chosen_main["roll"]
        for _ in range(base_rolls): 
            for _ in range(100): 
                all_results.append(random.randint(chosen_main["min"], chosen_main["max"]))
           
                if random.random() * 100 >= chosen_main["repeat"]:
                    break
    
    if all_results:
        total, average = sum(all_results), sum(all_results) / len(all_results)
        
        if use_random:
            display_name_random = chosen_main['name'] if chosen_main['name'] else chosen_main['label']
            st.success(f"選ばれたサイコロ：{display_name_random}\n\n結果 ({len(all_results)}個): {all_results}\n\n合計: {total} | 平均: {average:.2f}")
        else:
            st.success(f"結果 ({len(all_results)}個): {all_results}\n\n合計: {total} | 平均: {average:.2f}")

        if use_random:
            hist_name = f"[{random_set_name}] {chosen_main['name'] if chosen_main['name'] else chosen_main['label']}"
        else:
            hist_name = chosen_main.get("name") if chosen_main.get("name") else "未設定"

        c.execute("INSERT INTO dice_history (dicename, roll, total, average) VALUES (?, ?, ?, ?)",
                  (hist_name, len(all_results), total, average))
        conn.commit()

if not use_random:
    if st.button("この設定を保存"):
        if name:
            c.execute("INSERT OR REPLACE INTO dice_presets VALUES (?, ?, ?, ?)", (name, minn, maxx, roll))
            conn.commit()
            st.rerun()

st.divider()
st.subheader("過去の実行履歴")
if st.button("履歴を消去"):
    c.execute("DELETE FROM dice_history")
    conn.commit()
    st.rerun()

c.execute("SELECT dicename, roll, total, average FROM dice_history ORDER BY id DESC LIMIT 10")
rows = c.fetchall()

if rows:
    df = pd.DataFrame(rows, columns=["名前", "総回数", "合計", "平均"])
    st.dataframe(df, hide_index=True, use_container_width=True)

conn.close()