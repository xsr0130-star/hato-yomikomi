import re
import pandas as pd
import streamlit as st

st.set_page_config(page_title="データ整理・抽出ツール", layout="wide")
st.title("データ整理・抽出ツール（クラウド版）")
st.caption("貼り付けたテキストやCSVを整形・フィルタリングしてCSV出力できます。")

with st.sidebar:
    st.header("抽出・整形設定")
    mode = st.radio(
        "処理モード",
        ["行ごとに整理（空行・重複除去）", "正規表現でパターン抽出"],
    )
    keyword = st.text_input("絞り込みキーワード（任意）", placeholder="例: 大阪 / 丁目 / 06-")
    pattern = st.text_input(
        "抽出パターン（正規表現）",
        value=r"[0-9０-９]{2,4}-[0-9０-９]{2,4}-[0-9０-９]{3,4}",
        help="例: 電話番号や郵便番号などのパターンを指定します。",
    )
    normalize_width = st.checkbox("全角英数字・記号を半角に変換", value=True)


def to_half_width(text: str) -> str:
    return text.translate(str.maketrans({chr(0xFF01 + i): chr(0x21 + i) for i in range(94)}))


raw_text = st.text_area(
    "対象テキストを入力（または下にCSVファイルをアップロード）",
    height=220,
    placeholder="ここに整理したいテキストを貼り付けてください...",
)

uploaded_file = st.file_uploader("CSVファイルをアップロード（任意）", type=["csv"])

lines: list[str] = []

if uploaded_file is not None:
    try:
        df_up = pd.read_csv(uploaded_file)
        st.subheader("アップロードCSVプレビュー")
        st.dataframe(df_up.head(20), use_container_width=True)
        lines.extend(df_up.astype(str).apply(lambda r: " | ".join(r.values), axis=1).tolist())
    except Exception as e:
        st.error(f"CSVの読み込みに失敗しました: {e}")

if raw_text.strip():
    lines.extend(raw_text.splitlines())

if lines:
    cleaned_rows = []
    seen = set()

    for line in lines:
        s = line.strip()
        if not s:
            continue
        if normalize_width:
            s = to_half_width(s)
        if keyword and keyword not in s:
            continue

        if mode == "行ごとに整理（空行・重複除去）":
            if s not in seen:
                seen.add(s)
                cleaned_rows.append({"整理後データ": s})
        else:
            matches = re.findall(pattern, s) if pattern else []
            for m in matches:
                key = (s, m)
                if key not in seen:
                    seen.add(key)
                    cleaned_rows.append({"抽出値": m, "元データ": s})

    result_df = pd.DataFrame(cleaned_rows)

    st.subheader(f"整理結果（{len(result_df)}件）")
    if not result_df.empty:
        st.dataframe(result_df, use_container_width=True)
        csv_data = result_df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="CSVをダウンロード",
            data=csv_data,
            file_name="extracted_data.csv",
            mime="text/csv",
        )
    else:
        st.info("条件に一致するデータがありませんでした。")
else:
    st.info("テキストを貼り付けるか、CSVファイルをアップロードしてください。")