"""
A股实时选股脚本
"""
import akshare as ak
import pandas as pd

print('正在获取实时行情（新浪）...')
spot = ak.stock_zh_a_spot()

print('正在获取财务数据（东方财富）...')
fin = ak.stock_yjbb_em(date='20241231')

# 重命名列
spot = spot.rename(columns={'代码':'code','名称':'name','最新价':'price','涨跌幅':'change_pct','成交量':'volume','成交额':'amount'})

# 只保留需要的财务列
fin_keep = fin[['股票代码','每股收益','营业总收入-营业总收入','营业总收入-同比增长','净利润-净利润','净利润-同比增长']].copy()
fin_keep = fin_keep.rename(columns={
    '股票代码':'code',
    '每股收益':'eps',
    '营业总收入-营业总收入':'revenue',
    '营业总收入-同比增长':'revenue_growth',
    '净利润-净利润':'net_profit',
    '净利润-同比增长':'profit_growth'
})

# 合并
merged = spot.merge(fin_keep, on='code', how='left')

# 转数值
for col in ['eps', 'revenue_growth', 'profit_growth', 'price', 'change_pct']:
    merged[col] = pd.to_numeric(merged[col], errors='coerce')

# 排除ST和退市
merged = merged[~merged['name'].str.contains('ST|退市', na=False)]

# ========= 策略1: 价值成长筛选 =========
print('\n' + '='*80)
print('【价值成长策略】利润增速>20%, 营收增速>10%, EPS>0.5, 价格>10元')
v1 = merged[
    (merged['profit_growth'] > 20) &
    (merged['revenue_growth'] > 10) &
    (merged['eps'] > 0.5) &
    (merged['price'] > 10)
].sort_values('profit_growth', ascending=False)

print(f'筛选出 {len(v1)} 只，前15只：')
print(f'{"代码":<8} {"名称":<10} {"价格":>8} {"涨跌幅":>8} {"EPS":>8} {"利润增速":>10} {"营收增速":>10}')
print('-' * 62)
for _, row in v1.head(15).iterrows():
    print(f'{row["code"]:<8} {row["name"]:<10} {row["price"]:>8.2f} {row["change_pct"]:>7.2f}% {row["eps"]:>8.2f} {row["profit_growth"]:>9.1f}% {row["revenue_growth"]:>9.1f}%')

# ========= 策略2: 高ROE潜力筛选 =========
print('\n' + '='*80)
print('【高EPS+稳定增长】EPS>2, 利润增速>10%, 营收正增长')
v2 = merged[
    (merged['eps'] > 2) &
    (merged['profit_growth'] > 10) &
    (merged['revenue_growth'] > 0)
].sort_values('eps', ascending=False)

print(f'筛选出 {len(v2)} 只，前15只：')
print(f'{"代码":<8} {"名称":<10} {"价格":>8} {"涨跌幅":>8} {"EPS":>8} {"利润增速":>10} {"营收增速":>10}')
print('-' * 62)
for _, row in v2.head(15).iterrows():
    print(f'{row["code"]:<8} {row["name"]:<10} {row["price"]:>8.2f} {row["change_pct"]:>7.2f}% {row["eps"]:>8.2f} {row["profit_growth"]:>9.1f}% {row["revenue_growth"]:>9.1f}%')
