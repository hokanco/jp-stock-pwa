#!/usr/bin/env python3
"""
東証銘柄の実データ (yfinance) と Gemini API (google-genai) による分析を統合し、
data/market-report.json を自動生成するスクリプト。

環境変数:
  GEMINI_API_KEY  - (任意) Gemini API キー。未設定時は実データのみ更新。
  GEMINI_MODEL    - (任意) 使用モデル (デフォルト: gemini-helium)
"""

import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
REPORT_PATH = ROOT_DIR / "data" / "market-report.json"
PORTFOLIO_PATH = ROOT_DIR / "scripts" / "portfolio.json"

JST = timezone(timedelta(hours=9))

# 監視対象マスタ（株主優待情報は無料APIで取りにくいためマスタ保持）
STOCK_MASTER = [
    {
        "code": "9432",
        "ticker": "9432.T",
        "name": "NTT",
        "sector": "情報・通信",
        "perk": "dポイント（2年以上1,500pt、5年以上3,000pt）",
        "perkMonth": "3月",
        "perkValue": 1500,
        "perkScore": 1.5,
        "fallbackPrice": 156.5,
        "fallbackDividend": 5.2,
        "fallbackPer": 11.8,
        "fallbackPbr": 1.32,
        "fallbackRating": 4.5,
        "fallbackLabel": "強気",
        "fallbackBuyTarget": 150,
        "fallbackSellTarget": 190,
        "fallbackShares": 1000,
    },
    {
        "code": "7203",
        "ticker": "7203.T",
        "name": "トヨタ自動車",
        "sector": "輸送用機器",
        "perk": "なし",
        "perkMonth": "3月・9月",
        "perkValue": 0,
        "perkScore": 1.0,
        "fallbackPrice": 2890,
        "fallbackDividend": 90,
        "fallbackPer": 9.4,
        "fallbackPbr": 1.08,
        "fallbackRating": 4.6,
        "fallbackLabel": "強気",
        "fallbackBuyTarget": 2700,
        "fallbackSellTarget": 3400,
        "fallbackShares": 100,
    },
    {
        "code": "8267",
        "ticker": "8267.T",
        "name": "イオン",
        "sector": "小売業",
        "perk": "オーナーズカード（買物3〜7%還元＋映画割引）",
        "perkMonth": "2月・8月",
        "perkValue": 12000,
        "perkScore": 2.0,
        "fallbackPrice": 3720,
        "fallbackDividend": 40,
        "fallbackPer": 62.4,
        "fallbackPbr": 2.85,
        "fallbackRating": 3.6,
        "fallbackLabel": "やや強気",
        "fallbackBuyTarget": 3450,
        "fallbackSellTarget": 4100,
        "fallbackShares": 100,
    },
    {
        "code": "8306",
        "ticker": "8306.T",
        "name": "三菱UFJ FG",
        "sector": "銀行業",
        "perk": "なし",
        "perkMonth": "3月・9月",
        "perkValue": 0,
        "perkScore": 1.0,
        "fallbackPrice": 1845,
        "fallbackDividend": 60,
        "fallbackPer": 12.1,
        "fallbackPbr": 1.05,
        "fallbackRating": 4.7,
        "fallbackLabel": "強気",
        "fallbackBuyTarget": 1650,
        "fallbackSellTarget": 1800,
        "fallbackShares": 200,
    },
    {
        "code": "2914",
        "ticker": "2914.T",
        "name": "JT（日本たばこ産業）",
        "sector": "食料品",
        "perk": "なし（配当還元集中）",
        "perkMonth": "6月・12月",
        "perkValue": 0,
        "perkScore": 1.0,
        "fallbackPrice": 4120,
        "fallbackDividend": 194,
        "fallbackPer": 14.5,
        "fallbackPbr": 1.88,
        "fallbackRating": 4.2,
        "fallbackLabel": "強気",
        "fallbackBuyTarget": 3950,
        "fallbackSellTarget": 4600,
        "fallbackShares": 100,
    },
    {
        "code": "9433",
        "ticker": "9433.T",
        "name": "KDDI",
        "sector": "情報・通信",
        "perk": "Pontaポイント / 関連サービス特典（2,000円相当〜）",
        "perkMonth": "3月",
        "perkValue": 2000,
        "perkScore": 1.6,
        "fallbackPrice": 4860,
        "fallbackDividend": 145,
        "fallbackPer": 14.2,
        "fallbackPbr": 1.82,
        "fallbackRating": 4.4,
        "fallbackLabel": "強気",
        "fallbackBuyTarget": 4600,
        "fallbackSellTarget": 5400,
        "fallbackShares": 100,
    },
    {
        "code": "8316",
        "ticker": "8316.T",
        "name": "三井住友FG",
        "sector": "銀行業",
        "perk": "なし",
        "perkMonth": "3月・9月",
        "perkValue": 0,
        "perkScore": 1.0,
        "fallbackPrice": 3680,
        "fallbackDividend": 120,
        "fallbackPer": 12.6,
        "fallbackPbr": 0.96,
        "fallbackRating": 4.5,
        "fallbackLabel": "強気",
        "fallbackBuyTarget": 3400,
        "fallbackSellTarget": 4100,
        "fallbackShares": 100,
    },
    {
        "code": "3003",
        "ticker": "3003.T",
        "name": "ヒューリック",
        "sector": "不動産業",
        "perk": "カタログギフト（3,000円相当、300株〜※長期条件あり）",
        "perkMonth": "12月",
        "perkValue": 3000,
        "perkScore": 1.7,
        "fallbackPrice": 1410,
        "fallbackDividend": 54,
        "fallbackPer": 10.6,
        "fallbackPbr": 1.35,
        "fallbackRating": 4.1,
        "fallbackLabel": "やや強気",
        "fallbackBuyTarget": 1450,
        "fallbackSellTarget": 1700,
        "fallbackShares": 300,
    },
    {
        "code": "9434",
        "ticker": "9434.T",
        "name": "ソフトバンク",
        "sector": "情報・通信",
        "perk": "PayPayマネーライト1,000円分（1年以上保有）",
        "perkMonth": "3月・9月",
        "perkValue": 1000,
        "perkScore": 1.5,
        "fallbackPrice": 198.5,
        "fallbackDividend": 8.6,
        "fallbackPer": 18.2,
        "fallbackPbr": 3.74,
        "fallbackRating": 3.9,
        "fallbackLabel": "やや強気",
        "fallbackBuyTarget": 190,
        "fallbackSellTarget": 225,
        "fallbackShares": 500,
    },
    {
        "code": "8058",
        "ticker": "8058.T",
        "name": "三菱商事",
        "sector": "卸売業",
        "perk": "なし（累進配当・自社株買い積極）",
        "perkMonth": "3月・9月",
        "perkValue": 0,
        "perkScore": 1.0,
        "fallbackPrice": 2650,
        "fallbackDividend": 100,
        "fallbackPer": 11.2,
        "fallbackPbr": 1.15,
        "fallbackRating": 4.4,
        "fallbackLabel": "強気",
        "fallbackBuyTarget": 2500,
        "fallbackSellTarget": 3100,
        "fallbackShares": 100,
    },
]


# 米国株・ETF監視マスタ
US_STOCK_MASTER = [
    {
        "code": "AAPL",
        "ticker": "AAPL",
        "name": "Apple",
        "sector": "情報技術",
        "assetType": "stock",
        "dividendNote": "四半期配当・連続増配",
        "fallbackPrice": 245.0,
        "fallbackDividend": 1.04,
        "fallbackPer": 33.5,
        "fallbackPbr": 52.0,
        "fallbackRating": 4.4,
        "fallbackLabel": "強気",
        "fallbackBuyTarget": 225.0,
        "fallbackSellTarget": 275.0,
    },
    {
        "code": "MSFT",
        "ticker": "MSFT",
        "name": "Microsoft",
        "sector": "情報技術",
        "assetType": "stock",
        "dividendNote": "四半期配当・連続増配",
        "fallbackPrice": 440.0,
        "fallbackDividend": 3.32,
        "fallbackPer": 32.8,
        "fallbackPbr": 11.2,
        "fallbackRating": 4.7,
        "fallbackLabel": "強気",
        "fallbackBuyTarget": 410.0,
        "fallbackSellTarget": 495.0,
    },
    {
        "code": "NVDA",
        "ticker": "NVDA",
        "name": "NVIDIA",
        "sector": "半導体",
        "assetType": "stock",
        "dividendNote": "四半期配当（成長重視）",
        "fallbackPrice": 140.0,
        "fallbackDividend": 0.04,
        "fallbackPer": 46.0,
        "fallbackPbr": 48.0,
        "fallbackRating": 4.8,
        "fallbackLabel": "強気",
        "fallbackBuyTarget": 125.0,
        "fallbackSellTarget": 165.0,
    },
    {
        "code": "GOOGL",
        "ticker": "GOOGL",
        "name": "Alphabet",
        "sector": "通信サービス",
        "assetType": "stock",
        "dividendNote": "四半期配当・自社株買い",
        "fallbackPrice": 195.0,
        "fallbackDividend": 0.80,
        "fallbackPer": 22.4,
        "fallbackPbr": 7.1,
        "fallbackRating": 4.6,
        "fallbackLabel": "強気",
        "fallbackBuyTarget": 180.0,
        "fallbackSellTarget": 225.0,
    },
    {
        "code": "AMZN",
        "ticker": "AMZN",
        "name": "Amazon",
        "sector": "一般消費財",
        "assetType": "stock",
        "dividendNote": "無配（成長投資集中）",
        "fallbackPrice": 225.0,
        "fallbackDividend": 0.0,
        "fallbackPer": 38.5,
        "fallbackPbr": 8.4,
        "fallbackRating": 4.6,
        "fallbackLabel": "強気",
        "fallbackBuyTarget": 205.0,
        "fallbackSellTarget": 260.0,
    },
    {
        "code": "KO",
        "ticker": "KO",
        "name": "Coca-Cola",
        "sector": "生活必需品",
        "assetType": "stock",
        "dividendNote": "四半期配当・60年以上連続増配",
        "fallbackPrice": 63.0,
        "fallbackDividend": 1.94,
        "fallbackPer": 22.1,
        "fallbackPbr": 10.5,
        "fallbackRating": 4.2,
        "fallbackLabel": "やや強気",
        "fallbackBuyTarget": 60.0,
        "fallbackSellTarget": 72.0,
    },
    {
        "code": "PG",
        "ticker": "PG",
        "name": "Procter & Gamble",
        "sector": "生活必需品",
        "assetType": "stock",
        "dividendNote": "四半期配当・65年以上連続増配",
        "fallbackPrice": 168.0,
        "fallbackDividend": 4.03,
        "fallbackPer": 25.0,
        "fallbackPbr": 7.6,
        "fallbackRating": 4.1,
        "fallbackLabel": "やや強気",
        "fallbackBuyTarget": 158.0,
        "fallbackSellTarget": 186.0,
    },
    {
        "code": "JNJ",
        "ticker": "JNJ",
        "name": "Johnson & Johnson",
        "sector": "ヘルスケア",
        "assetType": "stock",
        "dividendNote": "四半期配当・60年以上連続増配",
        "fallbackPrice": 152.0,
        "fallbackDividend": 4.96,
        "fallbackPer": 15.2,
        "fallbackPbr": 4.9,
        "fallbackRating": 4.0,
        "fallbackLabel": "やや強気",
        "fallbackBuyTarget": 146.0,
        "fallbackSellTarget": 172.0,
    },
    {
        "code": "VYM",
        "ticker": "VYM",
        "name": "Vanguard High Dividend ETF",
        "sector": "高配当ETF",
        "assetType": "etf",
        "dividendNote": "年4回分配・米国高配当分散",
        "fallbackPrice": 130.0,
        "fallbackDividend": 3.55,
        "fallbackPer": 18.0,
        "fallbackPbr": 2.9,
        "fallbackRating": 4.5,
        "fallbackLabel": "強気",
        "fallbackBuyTarget": 122.0,
        "fallbackSellTarget": 145.0,
    },
    {
        "code": "SCHD",
        "ticker": "SCHD",
        "name": "Schwab US Dividend ETF",
        "sector": "配当成長ETF",
        "assetType": "etf",
        "dividendNote": "年4回分配・財務優良増配ETF",
        "fallbackPrice": 28.5,
        "fallbackDividend": 1.02,
        "fallbackPer": 16.5,
        "fallbackPbr": 3.2,
        "fallbackRating": 4.5,
        "fallbackLabel": "強気",
        "fallbackBuyTarget": 26.5,
        "fallbackSellTarget": 33.0,
    },
]


def load_json_safe(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def safe_float(value, default=None):
    try:
        if value is None:
            return default
        num = float(value)
        if num != num:  # NaN
            return default
        return num
    except (TypeError, ValueError):
        return default


def fetch_market_stocks(prev_stocks_by_code: dict) -> tuple[list[dict], int]:
    """yfinance で東証の最新株価・配当・PER・PBRを取得。失敗時は前回値を維持。"""
    yf = None
    try:
        import yfinance as yf_mod
        yf = yf_mod
    except ImportError:
        print("[WARN] yfinance が未インストールのため前回値/デフォルト値を使用します。", file=sys.stderr)

    results = []
    live_count = 0

    for item in STOCK_MASTER:
        code = item["code"]
        prev = prev_stocks_by_code.get(code, {})

        price = safe_float(prev.get("price"), item["fallbackPrice"])
        dividend = safe_float(prev.get("dividendPerShare"), item["fallbackDividend"])
        per = safe_float(prev.get("per"), item["fallbackPer"])
        pbr = safe_float(prev.get("pbr"), item["fallbackPbr"])
        price_source = prev.get("priceSource", "cached")

        if yf is not None:
            try:
                tk = yf.Ticker(item["ticker"])
                hist = tk.history(period="5d")
                if not hist.empty and "Close" in hist:
                    fetched_price = safe_float(hist["Close"].dropna().iloc[-1])
                    if fetched_price and fetched_price > 0:
                        price = round(fetched_price, 1)
                        price_source = "yfinance"
                        live_count += 1

                info = tk.info or {}
                div_rate = safe_float(info.get("dividendRate"))
                if div_rate is not None and div_rate >= 0:
                    dividend = round(div_rate, 2)
                fwd_pe = safe_float(info.get("forwardPE")) or safe_float(info.get("trailingPE"))
                if fwd_pe and 0 < fwd_pe < 500:
                    per = round(fwd_pe, 1)
                pb = safe_float(info.get("priceToBook"))
                if pb and 0 < pb < 100:
                    pbr = round(pb, 2)
            except Exception as exc:
                print(f"[WARN] {item['ticker']} の取得失敗: {exc}", file=sys.stderr)

        # 最低投資額（ヒューリックは優待条件300株、他は100株）
        min_units = 300 if code == "3003" else 100
        min_investment = round(price * min_units)

        results.append({
            "code": code,
            "name": item["name"],
            "sector": item["sector"],
            "price": price,
            "dividendPerShare": dividend,
            "analystRating": safe_float(prev.get("analystRating"), item["fallbackRating"]),
            "analystLabel": prev.get("analystLabel", item["fallbackLabel"]),
            "perk": item["perk"],
            "perkMonth": item["perkMonth"],
            "perkValue": item["perkValue"],
            "perkScore": item["perkScore"],
            "minInvestment": min_investment,
            "per": per,
            "pbr": pbr,
            "buyTarget": safe_float(prev.get("buyTarget"), item["fallbackBuyTarget"]),
            "sellTarget": safe_float(prev.get("sellTarget"), item["fallbackSellTarget"]),
            "aiReason": prev.get("aiReason", "高配当・株主優待・業績安定性を総合評価した注目銘柄。"),
            "priceSource": price_source,
        })

    return results, live_count


def run_gemini_analysis(stocks: list[dict]) -> dict | None:
    """Gemini API (google-genai) で実データに基づく銘柄分析とおすすめ構成を生成。"""
    api_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if not api_key:
        print("[INFO] GEMINI_API_KEY が未設定のため、AI分析ステップをスキップします。")
        return None

    try:
        from google import genai
    except ImportError:
        print("[WARN] google-genai が未インストールのため、AI分析をスキップします。", file=sys.stderr)
        return None

    model = (os.environ.get("GEMINI_MODEL") or "gemini-helium").strip()
    compact_stocks = [
        {
            "code": s["code"],
            "name": s["name"],
            "sector": s["sector"],
            "price": s["price"],
            "dividendPerShare": s["dividendPerShare"],
            "dividendYieldPct": round((s["dividendPerShare"] / s["price"]) * 100, 2) if s["price"] > 0 else 0,
            "per": s["per"],
            "pbr": s["pbr"],
            "perk": s["perk"],
            "perkValue": s["perkValue"],
            "minInvestment": s["minInvestment"],
        }
        for s in stocks
    ]

    prompt = (
        "あなたは個人投資家向けの日本株アナリストです。"
        "以下の最新の実データ（東証銘柄の株価・予想配当・PER・PBR・株主優待）のみを根拠に、"
        "「高配当＋株主優待バランス型」のおすすめ分析とポートフォリオ構成を日本語JSONで返してください。\n"
        "制約:\n"
        "- 提供された数値と矛盾しないこと（株価はそのまま基準にする）\n"
        "- marketSummary は60〜110文字程度で簡潔に\n"
        "- 各銘柄の aiReason は35〜65文字程度で、買い時・優待・配当・リスクの要点を記載\n"
        "- analystRating は 1.0〜5.0、analystLabel は「強気」「やや強気」「中立」「やや弱気」のいずれか\n"
        "- buyTarget は現在値の約0.88〜0.98倍、sellTarget は約1.05〜1.25倍の妥当な価格にする\n"
        "- recommendedPortfolio は4〜5銘柄のバランス型構成（100株単位）にする\n\n"
        f"対象銘柄データ:\n{json.dumps(compact_stocks, ensure_ascii=False)}"
    )

    schema = {
        "type": "object",
        "properties": {
            "marketSummary": {"type": "string"},
            "stockInsights": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "code": {"type": "string"},
                        "analystRating": {"type": "number"},
                        "analystLabel": {"type": "string"},
                        "buyTarget": {"type": "number"},
                        "sellTarget": {"type": "number"},
                        "aiReason": {"type": "string"},
                    },
                    "required": ["code", "analystRating", "analystLabel", "buyTarget", "sellTarget", "aiReason"],
                },
            },
            "recommendedPortfolio": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "code": {"type": "string"},
                        "shares": {"type": "integer"},
                        "rationale": {"type": "string"},
                    },
                    "required": ["code", "shares", "rationale"],
                },
            },
        },
        "required": ["marketSummary", "stockInsights", "recommendedPortfolio"],
    }

    try:
        client = genai.Client(api_key=api_key)
        interaction = client.interactions.create(
            model=model,
            input=prompt,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": schema,
            },
        )
        raw_text = interaction.output_text
        if not raw_text:
            print("[WARN] Gemini から空の応答が返りました。", file=sys.stderr)
            return None
        parsed = json.loads(raw_text)
        parsed["_model"] = model
        print(f"[OK] Gemini ({model}) によるおすすめ分析を生成しました。")
        return parsed
    except Exception as exc:
        print(f"[WARN] Gemini API 呼び出し失敗: {exc}", file=sys.stderr)
        return None


def fetch_usd_jpy(default_rate: float = 155.0) -> float:
    """yfinance で USD/JPY 参考為替レートを取得。失敗時は前回値またはデフォルト値を返す。"""
    try:
        import yfinance as yf_mod
        hist = yf_mod.Ticker("USDJPY=X").history(period="5d")
        if not hist.empty and "Close" in hist:
            rate = safe_float(hist["Close"].dropna().iloc[-1])
            if rate and 50 < rate < 400:
                return round(rate, 2)
    except Exception as exc:
        print(f"[WARN] USDJPY=X の取得失敗: {exc}", file=sys.stderr)
    return round(float(default_rate or 155.0), 2)


def select_recommended_us_tickers(usd_jpy: float, prev_us_by_code: dict) -> tuple[list[dict], str]:
    """Gemini API で本日おすすめの米国株・ETF 10銘柄を動的に選定する。失敗時は既存/デフォルトを返す。"""
    api_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if not api_key:
        return US_STOCK_MASTER, "fallback"

    try:
        from google import genai
    except ImportError:
        return US_STOCK_MASTER, "fallback"

    model = (os.environ.get("GEMINI_MODEL") or "gemini-helium").strip()
    today_str = datetime.now(JST).strftime("%Y年%m月%d日")
    prompt = (
        f"今日は{today_str}です。あなたは日本の個人投資家向けの米国株アナリストです（参考為替: 1ドル={usd_jpy}円）。\n"
        "NYSE / NASDAQ に上場している実在の流動性が高い米国個別株・ETFの中から、"
        "現在の市場環境・業績トレンド・配当/連続増配・分散の観点で「今注目すべきおすすめ10銘柄」を動的に選定してください。\n"
        "要件:\n"
        "- 必ず重複なしのちょうど10銘柄を選ぶこと\n"
        "- 成長株（AI・テック・半導体等）5〜6銘柄、配当・ディフェンシブ（連続増配・ヘルスケア・生活必需品・金融・公益等）2〜3銘柄、ETF（VOO/QQQ/VYM/SCHD/HDV等）1〜2銘柄のバランスにすること\n"
        "- 毎回同じ定番10銘柄に固定せず、景気・セクター動向を踏まえて幅広く選ぶこと\n"
        "- ticker は Yahoo Finance でそのまま取得できる正確なティッカー記号（例: AAPL, BRK-B, JPM, COST, ABBV, VYM）にすること\n"
        "- assetType は 'stock' または 'etf' のいずれかにすること\n"
        "- dividendNote は20文字以内の日本語（例: 四半期配当・連続増配 / 無配（成長重視） / 年4回分配ETF）"
    )

    schema = {
        "type": "object",
        "properties": {
            "picks": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "ticker": {"type": "string"},
                        "name": {"type": "string"},
                        "sector": {"type": "string"},
                        "assetType": {"type": "string"},
                        "dividendNote": {"type": "string"},
                    },
                    "required": ["ticker", "name", "sector", "assetType", "dividendNote"],
                },
            }
        },
        "required": ["picks"],
    }

    try:
        client = genai.Client(api_key=api_key)
        interaction = client.interactions.create(
            model=model,
            input=prompt,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": schema,
            },
        )
        raw_text = interaction.output_text
        if not raw_text:
            return US_STOCK_MASTER, "fallback"
        parsed = json.loads(raw_text)
        picks = parsed.get("picks") or []

        cleaned = []
        seen = set()
        for p in picks:
            tk = str(p.get("ticker") or "").strip().upper()
            if not tk or tk in seen or len(tk) > 10:
                continue
            seen.add(tk)
            prev = prev_us_by_code.get(tk, {})
            asset_type = "etf" if str(p.get("assetType", "")).lower() == "etf" else "stock"
            cleaned.append({
                "code": tk,
                "ticker": tk,
                "name": str(p.get("name") or tk).strip(),
                "sector": str(p.get("sector") or "米国株").strip(),
                "assetType": asset_type,
                "dividendNote": str(p.get("dividendNote") or "米国上場").strip(),
                "fallbackPrice": safe_float(prev.get("price"), 100.0),
                "fallbackDividend": safe_float(prev.get("dividendPerShare"), 0.0),
                "fallbackPer": safe_float(prev.get("per"), 0.0),
                "fallbackPbr": safe_float(prev.get("pbr"), 0.0),
                "fallbackRating": safe_float(prev.get("analystRating"), 4.2),
                "fallbackLabel": prev.get("analystLabel", "やや強気"),
                "fallbackBuyTarget": safe_float(prev.get("buyTarget"), 0.0),
                "fallbackSellTarget": safe_float(prev.get("sellTarget"), 0.0),
            })

        if len(cleaned) >= 5:
            selected = cleaned[:10]
            print(f"[OK] Gemini ({model}) がおすすめ米国株 {len(selected)} 銘柄を動的選定しました: {', '.join(s['code'] for s in selected)}")
            return selected, "ai-dynamic"
    except Exception as exc:
        print(f"[WARN] Gemini 米国株選定失敗（デフォルト使用）: {exc}", file=sys.stderr)

    return US_STOCK_MASTER, "fallback"


def fetch_us_market_stocks(prev_us_by_code: dict, us_targets: list[dict] | None = None) -> tuple[list[dict], int]:
    """yfinance で指定された米国株・ETFリストの最新株価(USD)・配当・PER・PBRを取得。"""
    targets = us_targets if us_targets else US_STOCK_MASTER
    yf = None
    try:
        import yfinance as yf_mod
        yf = yf_mod
    except ImportError:
        print("[WARN] yfinance が未インストールのため米国株は前回値/デフォルト値を使用します。", file=sys.stderr)

    results = []
    live_count = 0

    for item in targets:
        code = item["code"]
        prev = prev_us_by_code.get(code, {})

        price = safe_float(prev.get("price"), item.get("fallbackPrice", 0.0))
        dividend = safe_float(prev.get("dividendPerShare"), item.get("fallbackDividend", 0.0))
        per = safe_float(prev.get("per"), item.get("fallbackPer", 0.0))
        pbr = safe_float(prev.get("pbr"), item.get("fallbackPbr", 0.0))
        price_source = prev.get("priceSource", "cached")

        if yf is not None:
            try:
                tk = yf.Ticker(item["ticker"])
                hist = tk.history(period="5d")
                if not hist.empty and "Close" in hist:
                    fetched_price = safe_float(hist["Close"].dropna().iloc[-1])
                    if fetched_price and fetched_price > 0:
                        price = round(fetched_price, 2)
                        price_source = "yfinance"
                        live_count += 1

                info = tk.info or {}
                div_rate = safe_float(info.get("dividendRate"))
                if div_rate is not None and div_rate >= 0:
                    dividend = round(div_rate, 2)
                elif item["assetType"] == "etf":
                    yld = safe_float(info.get("yield")) or safe_float(info.get("dividendYield"))
                    if yld and 0 < yld < 0.25:
                        dividend = round(price * yld, 2)
                fwd_pe = safe_float(info.get("forwardPE")) or safe_float(info.get("trailingPE"))
                if fwd_pe and 0 < fwd_pe < 500:
                    per = round(fwd_pe, 1)
                pb = safe_float(info.get("priceToBook"))
                if pb and 0 < pb < 200:
                    pbr = round(pb, 2)
            except Exception as exc:
                print(f"[WARN] {item['ticker']} の取得失敗: {exc}", file=sys.stderr)

        # 動的選定で価格が取得できなかった銘柄は表示崩れ防止のためスキップ
        if not price or price <= 0:
            continue

        buy_target = safe_float(prev.get("buyTarget"), item.get("fallbackBuyTarget", 0.0))
        sell_target = safe_float(prev.get("sellTarget"), item.get("fallbackSellTarget", 0.0))
        if buy_target <= 0:
            buy_target = round(price * 0.93, 2)
        if sell_target <= 0:
            sell_target = round(price * 1.15, 2)

        results.append({
            "code": code,
            "name": item["name"],
            "sector": item["sector"],
            "assetType": item["assetType"],
            "currency": "USD",
            "price": price,
            "dividendPerShare": dividend,
            "dividendNote": item["dividendNote"],
            "analystRating": safe_float(prev.get("analystRating"), item.get("fallbackRating", 4.2)),
            "analystLabel": prev.get("analystLabel", item.get("fallbackLabel", "やや強気")),
            "per": per,
            "pbr": pbr,
            "buyTarget": buy_target,
            "sellTarget": sell_target,
            "aiReason": prev.get("aiReason", "米国市場を代表する優良銘柄。成長性と配当バランスを確認。"),
            "priceSource": price_source,
        })

    return results, live_count


def run_gemini_us_analysis(us_stocks: list[dict], usd_jpy: float) -> dict | None:
    """Gemini API で米国株・ETFのおすすめ分析を生成。"""
    api_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if not api_key:
        return None

    try:
        from google import genai
    except ImportError:
        return None

    model = (os.environ.get("GEMINI_MODEL") or "gemini-helium").strip()
    compact_us = [
        {
            "code": s["code"],
            "name": s["name"],
            "sector": s["sector"],
            "assetType": s["assetType"],
            "priceUSD": s["price"],
            "dividendPerShareUSD": s["dividendPerShare"],
            "dividendYieldPct": round((s["dividendPerShare"] / s["price"]) * 100, 2) if s["price"] > 0 else 0,
            "per": s["per"],
            "pbr": s["pbr"],
            "dividendNote": s["dividendNote"],
        }
        for s in us_stocks
    ]

    prompt = (
        f"あなたは日本の個人投資家向けの米国株アナリストです（参考為替: 1ドル={usd_jpy}円）。"
        "以下の最新の実データ（米ドル建て株価・配当・PER・PBR）のみを根拠に、"
        "「成長株と高配当・連続増配のバランス」を重視した米国株おすすめ分析を日本語JSONで返してください。\n"
        "制約:\n"
        "- usMarketSummary は60〜110文字程度で簡潔に（為替リスクにも軽く触れる）\n"
        "- 各銘柄の aiReason は35〜65文字程度で、強み・配当・バリュエーション・リスクの要点を記載\n"
        "- analystRating は 1.0〜5.0、analystLabel は「強気」「やや強気」「中立」「やや弱気」のいずれか\n"
        "- buyTarget / sellTarget は米ドル建てで現在値の約0.88〜0.98倍 / 1.05〜1.25倍の妥当な価格にする\n\n"
        f"対象米国株データ:\n{json.dumps(compact_us, ensure_ascii=False)}"
    )

    schema = {
        "type": "object",
        "properties": {
            "usMarketSummary": {"type": "string"},
            "usStockInsights": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "code": {"type": "string"},
                        "analystRating": {"type": "number"},
                        "analystLabel": {"type": "string"},
                        "buyTarget": {"type": "number"},
                        "sellTarget": {"type": "number"},
                        "aiReason": {"type": "string"},
                    },
                    "required": ["code", "analystRating", "analystLabel", "buyTarget", "sellTarget", "aiReason"],
                },
            },
        },
        "required": ["usMarketSummary", "usStockInsights"],
    }

    try:
        client = genai.Client(api_key=api_key)
        interaction = client.interactions.create(
            model=model,
            input=prompt,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": schema,
            },
        )
        raw_text = interaction.output_text
        if not raw_text:
            return None
        parsed = json.loads(raw_text)
        print(f"[OK] Gemini ({model}) による米国株分析を生成しました。")
        return parsed
    except Exception as exc:
        print(f"[WARN] Gemini 米国株API 呼び出し失敗: {exc}", file=sys.stderr)
        return None


def sync_portfolio_prices(stocks_by_code: dict, recommended_holdings: list[dict]) -> None:
    """scripts/portfolio.json の現在値・目標価格を最新データに同期。"""
    portfolio = load_json_safe(PORTFOLIO_PATH)
    if not portfolio:
        portfolio = {"appUrl": "./index.html", "holdings": [], "watchlist": [], "subscriptions": []}

    holdings = portfolio.get("holdings") or []
    if not holdings and recommended_holdings:
        portfolio["holdings"] = recommended_holdings
    else:
        for h in holdings:
            s = stocks_by_code.get(h.get("code"))
            if s:
                h["currentPrice"] = s["price"]
                h["dividendPerShare"] = s["dividendPerShare"]
                h["analystRating"] = s["analystRating"]
                h["buyTarget"] = s["buyTarget"]
                h["sellTarget"] = s["sellTarget"]

    portfolio["watchlist"] = [
        {
            "code": s["code"],
            "name": s["name"],
            "currentPrice": s["price"],
            "dividendPerShare": s["dividendPerShare"],
            "analystRating": s["analystRating"],
            "perkValue": s["perkValue"],
            "perkScore": s["perkScore"],
            "buyTarget": s["buyTarget"],
            "sellTarget": s["sellTarget"],
            "aiReason": s["aiReason"],
        }
        for s in stocks_by_code.values()
    ]
    portfolio["updatedAt"] = datetime.now(JST).isoformat(timespec="seconds")

    PORTFOLIO_PATH.write_text(
        json.dumps(portfolio, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    prev_report = load_json_safe(REPORT_PATH)
    prev_stocks_by_code = {
        s.get("code"): s for s in (prev_report.get("stocks") or []) if s.get("code")
    }

    stocks, live_count = fetch_market_stocks(prev_stocks_by_code)
    stocks_by_code = {s["code"]: s for s in stocks}

    ai_result = run_gemini_analysis(stocks)
    market_summary = prev_report.get(
        "marketSummary",
        "高配当・株主優待・業績安定性をバランスよく組み合わせた日本株セレクションです。",
    )
    ai_model = prev_report.get("aiModel", "")
    ai_enabled = False

    if ai_result:
        ai_enabled = True
        ai_model = ai_result.get("_model", "gemini-helium")
        if ai_result.get("marketSummary"):
            market_summary = ai_result["marketSummary"]

        for ins in ai_result.get("stockInsights") or []:
            code = ins.get("code")
            if code in stocks_by_code:
                st = stocks_by_code[code]
                rating = safe_float(ins.get("analystRating"))
                if rating is not None:
                    st["analystRating"] = round(min(5.0, max(1.0, rating)), 1)
                if ins.get("analystLabel"):
                    st["analystLabel"] = str(ins["analystLabel"])
                bt = safe_float(ins.get("buyTarget"))
                st_price = safe_float(ins.get("sellTarget"))
                if bt and bt > 0:
                    st["buyTarget"] = round(bt, 1 if st["price"] < 500 else 0)
                if st_price and st_price > 0:
                    st["sellTarget"] = round(st_price, 1 if st["price"] < 500 else 0)
                if ins.get("aiReason"):
                    st["aiReason"] = str(ins["aiReason"])

    # おすすめ保有構成を組み立て
    recommended_holdings = []
    if ai_result and ai_result.get("recommendedPortfolio"):
        for rec in ai_result["recommendedPortfolio"]:
            code = rec.get("code")
            s = stocks_by_code.get(code)
            if not s:
                continue
            shares = max(100, int(rec.get("shares", 100)))
            recommended_holdings.append({
                "code": s["code"],
                "name": s["name"],
                "shares": shares,
                "avgPrice": s["price"],
                "currentPrice": s["price"],
                "dividendPerShare": s["dividendPerShare"],
                "buyTarget": s["buyTarget"],
                "sellTarget": s["sellTarget"],
                "perkValue": s["perkValue"],
                "analystRating": s["analystRating"],
                "rationale": rec.get("rationale", ""),
            })
    elif prev_report.get("recommendedPortfolio"):
        for rec in prev_report["recommendedPortfolio"]:
            s = stocks_by_code.get(rec.get("code"))
            if s:
                recommended_holdings.append({
                    **rec,
                    "currentPrice": s["price"],
                    "dividendPerShare": s["dividendPerShare"],
                    "buyTarget": s["buyTarget"],
                    "sellTarget": s["sellTarget"],
                    "analystRating": s["analystRating"],
                })
    else:
        for default_code, default_shares, note in [
            ("9432", 1000, "少額分散・継続保有のdポイント優待"),
            ("8306", 200, "金利上昇メリットの大型高配当"),
            ("8267", 100, "日常買物還元の主力優待株"),
            ("2914", 100, "ポートフォリオ全体の配当利回り底上げ"),
            ("3003", 300, "カタログ優待＋配当のバランス枠"),
        ]:
            s = stocks_by_code.get(default_code)
            if s:
                recommended_holdings.append({
                    "code": s["code"],
                    "name": s["name"],
                    "shares": default_shares,
                    "avgPrice": s["price"],
                    "currentPrice": s["price"],
                    "dividendPerShare": s["dividendPerShare"],
                    "buyTarget": s["buyTarget"],
                    "sellTarget": s["sellTarget"],
                    "perkValue": s["perkValue"],
                    "analystRating": s["analystRating"],
                    "rationale": note,
                })

    # 米国株・ETFデータと為替レートを取得（日本株レポートとは独立して安全に更新）
    prev_us_by_code = {
        s.get("code"): s for s in (prev_report.get("usStocks") or []) if s.get("code")
    }
    usd_jpy = fetch_usd_jpy(safe_float(prev_report.get("usdJpy"), 155.0))
    us_targets, us_selection_mode = select_recommended_us_tickers(usd_jpy, prev_us_by_code)
    us_stocks, us_live_count = fetch_us_market_stocks(prev_us_by_code, us_targets)
    if not us_stocks and us_selection_mode == "ai-dynamic":
        print("[WARN] 動的選定銘柄の取得が0件だったため、デフォルト10銘柄へフォールバックします。", file=sys.stderr)
        us_stocks, us_live_count = fetch_us_market_stocks(prev_us_by_code, US_STOCK_MASTER)
        us_selection_mode = "fallback"
    us_by_code = {s["code"]: s for s in us_stocks}

    us_ai_result = run_gemini_us_analysis(us_stocks, usd_jpy)
    us_market_summary = prev_report.get(
        "usMarketSummary",
        "成長テック株と連続増配・高配当ETFを組み合わせた米国株ウォッチリストです。円建て評価では為替変動（USD/JPY）もあわせてご確認ください。",
    )
    us_ai_enabled = False
    if us_ai_result:
        us_ai_enabled = True
        if us_ai_result.get("usMarketSummary"):
            us_market_summary = us_ai_result["usMarketSummary"]
        for ins in us_ai_result.get("usStockInsights") or []:
            code = ins.get("code")
            if code in us_by_code:
                st = us_by_code[code]
                rating = safe_float(ins.get("analystRating"))
                if rating is not None:
                    st["analystRating"] = round(min(5.0, max(1.0, rating)), 1)
                if ins.get("analystLabel"):
                    st["analystLabel"] = str(ins["analystLabel"])
                bt = safe_float(ins.get("buyTarget"))
                sp = safe_float(ins.get("sellTarget"))
                if bt and bt > 0:
                    st["buyTarget"] = round(bt, 2)
                if sp and sp > 0:
                    st["sellTarget"] = round(sp, 2)
                if ins.get("aiReason"):
                    st["aiReason"] = str(ins["aiReason"])

    if ai_enabled and live_count > 0:
        data_mode = "ai-live"
    elif live_count > 0:
        data_mode = "live"
    else:
        data_mode = "seed"

    now_jst = datetime.now(JST).isoformat(timespec="seconds")
    report = {
        "version": "2.3.0",
        "updatedAt": now_jst,
        "dataMode": data_mode,
        "liveStocksUpdated": live_count,
        "totalStocks": len(stocks),
        "aiEnabled": ai_enabled,
        "aiModel": ai_model,
        "marketSummary": market_summary,
        "stocks": stocks,
        "recommendedPortfolio": recommended_holdings,
        "usdJpy": usd_jpy,
        "usSelectionMode": us_selection_mode,
        "usLiveStocksUpdated": us_live_count,
        "usTotalStocks": len(us_stocks),
        "usAiEnabled": us_ai_enabled,
        "usMarketSummary": us_market_summary,
        "usStocks": us_stocks,
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    sync_portfolio_prices(stocks_by_code, recommended_holdings)

    print(
        f"[DONE] {REPORT_PATH} を更新しました "
        f"(mode={data_mode}, jp={live_count}/{len(stocks)}, us={us_live_count}/{len(us_stocks)}, "
        f"usdjpy={usd_jpy}, ai={ai_enabled}, us_ai={us_ai_enabled})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
