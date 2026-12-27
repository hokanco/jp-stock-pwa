#!/usr/bin/env node
/**
 * 毎日17:00 JST (08:00 UTC) に GitHub Actions から実行される
 * 日本株売買シグナル判定 & Web Push 通知送信スクリプト
 *
 * 必要な環境変数:
 *   VAPID_PUBLIC_KEY   - VAPID 公開鍵
 *   VAPID_PRIVATE_KEY  - VAPID 秘密鍵
 *   VAPID_SUBJECT      - 連絡先URI (例: mailto:you@example.com)
 *   PUSH_SUBSCRIPTION  - PushSubscription の JSON 文字列（単体 or 配列）
 *                        ※ 未指定時は scripts/portfolio.json の subscriptions を参照
 *   APP_URL            - (任意) 通知タップ時に開く公開URL
 *
 * オプション:
 *   --dry-run          - 送信を行わず判定結果と通知ペイロードのみ出力
 */

const fs = require('fs');
const path = require('path');

const IS_DRY_RUN = process.argv.includes('--dry-run');
const PORTFOLIO_PATH = path.resolve(__dirname, 'portfolio.json');

function loadPortfolio(filePath) {
  const raw = fs.readFileSync(filePath, 'utf-8');
  return JSON.parse(raw);
}

function calcDividendYield(price, dividendPerShare) {
  if (!price || price <= 0) return 0;
  return (Number(dividendPerShare || 0) / Number(price)) * 100;
}

function calcTotalScore(stock) {
  const divYield = calcDividendYield(stock.currentPrice, stock.dividendPerShare);
  const rating = Number(stock.analystRating || 3.0);
  const perkScore = Number(stock.perkScore || (stock.perkValue > 0 ? 1.5 : 1.0));
  return rating * divYield * perkScore;
}

function judgeSignal(item) {
  const price = Number(item.currentPrice || 0);
  const buyTarget = Number(item.buyTarget || 0);
  const sellTarget = Number(item.sellTarget || 0);
  const rating = Number(item.analystRating || 0);
  const divYield = calcDividendYield(price, item.dividendPerShare);

  if (sellTarget > 0 && price >= sellTarget) {
    return { key: 'sell', label: '売り推奨', reason: `売り目標${sellTarget}円到達` };
  }
  if ((buyTarget > 0 && price <= buyTarget) || (rating >= 4.0 && divYield >= 3.5)) {
    const reason = buyTarget > 0 && price <= buyTarget
      ? `買い目標${buyTarget}円以下`
      : `評価${rating.toFixed(1)}×配当${divYield.toFixed(1)}%`;
    return { key: 'buy', label: '買い推奨', reason };
  }
  return { key: 'hold', label: 'ホールド', reason: '目標レンジ内' };
}

function buildNotificationPayload(portfolio) {
  const holdings = Array.isArray(portfolio.holdings) ? portfolio.holdings : [];
  const watchlist = Array.isArray(portfolio.watchlist) ? portfolio.watchlist : holdings;

  // ① 本日の評価損益サマリー
  let totalCost = 0;
  let totalValue = 0;
  holdings.forEach((h) => {
    const shares = Number(h.shares || 0);
    totalCost += Number(h.avgPrice || 0) * shares;
    totalValue += Number(h.currentPrice || 0) * shares;
  });
  const totalPL = totalValue - totalCost;
  const totalPLPct = totalCost > 0 ? (totalPL / totalCost) * 100 : 0;
  const plSign = totalPL >= 0 ? '+' : '';
  const plYenStr = Math.round(totalPL).toLocaleString('ja-JP');

  // ② 買い時・売り時アラート（保有＋監視）
  const sellAlerts = [];
  const buyAlerts = [];
  const seen = new Set();

  [...holdings, ...watchlist].forEach((item) => {
    if (!item || seen.has(item.code)) return;
    seen.add(item.code);
    const sig = judgeSignal(item);
    if (sig.key === 'sell') sellAlerts.push(item.name);
    if (sig.key === 'buy') buyAlerts.push(item.name);
  });

  const alertParts = [];
  if (sellAlerts.length > 0) alertParts.push(`売:${sellAlerts.slice(0, 1).join('・')}`);
  if (buyAlerts.length > 0) alertParts.push(`買:${buyAlerts.slice(0, 1).join('・')}`);
  const alertText = alertParts.length > 0 ? alertParts.join(' ') : '目標到達なし';

  // ③ おすすめ高配当・優待銘柄ピックアップ
  const ranked = [...watchlist].sort((a, b) => calcTotalScore(b) - calcTotalScore(a));
  const topPick = ranked[0];
  let pickText = '注目銘柄あり';
  if (topPick) {
    const y = calcDividendYield(topPick.currentPrice, topPick.dividendPerShare).toFixed(1);
    const r = Number(topPick.analystRating || 0).toFixed(1);
    pickText = `注目:${topPick.name}(評価${r}・配当${y}%)`;
  }

  // タイトル20〜30文字、本文50〜70文字程度を目安に構成
  const title = `【17時日本株】損益${plSign}${plYenStr}円(${plSign}${totalPLPct.toFixed(1)}%)`;
  let body = `${alertText}｜${pickText}。最新評価と試算はアプリで確認できます。`;
  if (body.length > 72) {
    body = body.slice(0, 71) + '…';
  }

  return {
    title,
    body,
    url: process.env.APP_URL || portfolio.appUrl || './index.html',
    tag: 'jp-stock-daily',
    meta: {
      totalCost,
      totalValue,
      totalPL,
      totalPLPct: Number(totalPLPct.toFixed(2)),
      sellAlerts,
      buyAlerts,
      topPick: topPick ? topPick.name : null
    }
  };
}

function resolveSubscriptions(portfolio) {
  const envSub = process.env.PUSH_SUBSCRIPTION;
  if (envSub && envSub.trim()) {
    const parsed = JSON.parse(envSub);
    return Array.isArray(parsed) ? parsed : [parsed];
  }
  if (Array.isArray(portfolio.subscriptions)) {
    return portfolio.subscriptions.filter((s) => s && s.endpoint);
  }
  return [];
}

async function main() {
  const portfolio = loadPortfolio(PORTFOLIO_PATH);
  const payload = buildNotificationPayload(portfolio);

  console.log('=== デイリー日本株サマリー ===');
  console.log(`タイトル (${payload.title.length}文字): ${payload.title}`);
  console.log(`本文     (${payload.body.length}文字): ${payload.body}`);
  console.log('売り推奨:', payload.meta.sellAlerts.join(', ') || 'なし');
  console.log('買い推奨:', payload.meta.buyAlerts.join(', ') || 'なし');

  if (IS_DRY_RUN) {
    console.log('\n[--dry-run] 通知送信はスキップされました。');
    console.log(JSON.stringify({ title: payload.title, body: payload.body, url: payload.url }, null, 2));
    return;
  }

  const publicKey = (process.env.VAPID_PUBLIC_KEY || '').trim();
  const privateKey = (process.env.VAPID_PRIVATE_KEY || '').trim();
  let subject = (process.env.VAPID_SUBJECT || 'mailto:example@example.com').trim();
  if (subject && !subject.startsWith('mailto:') && !subject.startsWith('https://') && !subject.startsWith('http://') && subject.includes('@')) {
    subject = `mailto:${subject}`;
  }

  if (!publicKey || !privateKey) {
    throw new Error('環境変数 VAPID_PUBLIC_KEY と VAPID_PRIVATE_KEY を設定してください。');
  }

  const subscriptions = resolveSubscriptions(portfolio);
  if (subscriptions.length === 0) {
    console.warn('送信先の PushSubscription が見つかりませんでした。PUSH_SUBSCRIPTION または portfolio.json の subscriptions を設定してください。');
    return;
  }

  const webpush = require('web-push');
  webpush.setVapidDetails(subject, publicKey, privateKey);

  const wirePayload = JSON.stringify({
    title: payload.title,
    body: payload.body,
    url: payload.url,
    tag: payload.tag
  });

  let successCount = 0;
  let failCount = 0;

  for (let i = 0; i < subscriptions.length; i++) {
    const sub = subscriptions[i];
    try {
      await webpush.sendNotification(sub, wirePayload);
      successCount++;
      console.log(`[OK] 購読 #${i + 1} への送信成功`);
    } catch (err) {
      failCount++;
      console.error(`[ERROR] 購読 #${i + 1} 送信失敗:`, err.statusCode || '', err.message);
      if (err.statusCode === 404 || err.statusCode === 410) {
        console.error('  → この購読情報は期限切れまたは無効です。アプリ側で再購読して更新してください。');
      }
    }
  }

  console.log(`\n送信結果: 成功 ${successCount} 件 / 失敗 ${failCount} 件`);
  if (successCount === 0 && failCount > 0) {
    process.exitCode = 1;
  }
}

main().catch((err) => {
  console.error('Fatal error:', err.message);
  process.exit(1);
});
