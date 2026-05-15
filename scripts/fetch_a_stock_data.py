"""
A股选股数据获取脚本

功能：
1. 获取全部A股列表（含代码、名称、行业）
2. 获取实时行情（最新价、涨跌幅、成交量、换手率）
3. 获取财务数据（PE、PB、ROE、营收增速、利润增速等）
4. 按条件筛选股票
5. 输出标准化的CSV/JSON格式

依赖：
pip install akshare pandas

数据来源：东方财富、新浪财经等公开数据
"""

import akshare as ak
import pandas as pd
import json
import sys
import os
from datetime import datetime, timedelta


def get_all_stocks():
    """获取全部A股列表"""
    try:
        stock_info = ak.stock_zh_a_spot_em()
        # 重命名列
        stock_info = stock_info.rename(columns={
            '代码': 'code',
            '名称': 'name',
            '最新价': 'price',
            '涨跌幅': 'change_pct',
            '涨跌额': 'change_amount',
            '成交量': 'volume',
            '成交额': 'amount',
            '振幅': 'amplitude',
            '最高': 'high',
            '最低': 'low',
            '今开': 'open',
            '昨收': 'prev_close',
            '量比': 'volume_ratio',
            '换手率': 'turnover',
            '市盈率-动态': 'pe',
            '市净率': 'pb',
            '总市值': 'total_market_cap',
            '流通市值': 'free_market_cap',
            '60日涨跌幅': 'change_60d',
            '5日涨跌幅': 'change_5d',
            '20日涨跌幅': 'change_20d',
        })
        return stock_info
    except Exception as e:
        print(f"获取股票列表失败: {e}", file=sys.stderr)
        return None


def get_individual_quote(stock_code):
    """获取单只股票的详细行情数据"""
    try:
        # 判断交易所：6开头为上海，0/3开头为深圳
        if stock_code.startswith('6'):
            symbol = f"sh{stock_code}"
        else:
            symbol = f"sz{stock_code}"
        df = ak.stock_zh_a_hist(symbol=stock_code, period="daily",
                                start_date="20240101", end_date=datetime.now().strftime("%Y%m%d"),
                                adjust="qfq")
        return df
    except Exception as e:
        print(f"获取股票 {stock_code} 历史数据失败: {e}", file=sys.stderr)
        return None


def get_individual_latest():
    """获取单只股票最新财务数据"""
    try:
        df = ak.stock_individual_info_em(symbol="600519")
        return df
    except Exception as e:
        print(f"获取股票财务数据失败: {e}", file=sys.stderr)
        return None


def get_financial_data(stock_codes=None):
    """获取A股财务数据

    获取营收、利润、ROE等财务指标
    """
    try:
        # 获取利润表数据（使用akshare财务数据）
        # 注意：此接口返回全部A股的财务概要
        df = ak.stock_yjbb_em(date="20241231")  # 年报数据
        df = df.rename(columns={
            '股票代码': 'code',
            '股票简称': 'name',
            '每股未分配利润': 'retained_eps',
            '营业收入': 'revenue',
            '营业收入同比增长': 'revenue_growth',
            '营业收入环比增长': 'revenue_qoq',
            '净利润': 'net_profit',
            '净利润同比增长': 'profit_growth',
            '净利润环比增长': 'profit_qoq',
            '每股净资产': 'bps',
            '每股收益': 'eps',
            '每股现金流': 'cfps',
        })
        return df
    except Exception as e:
        print(f"获取财务数据失败: {e}", file=sys.stderr)
        return None


def filter_stocks(all_stocks, conditions):
    """按条件筛选股票

    conditions 格式：
    {
        'pe_min': 0, 'pe_max': 20,        # 市盈率范围
        'pb_min': 0, 'pb_max': 5,          # 市净率范围
        'price_min': 0, 'price_max': 100,  # 价格范围
        'turnover_min': 0, 'turnover_max': 30,  # 换手率范围
        'market_cap_min': 0,                # 最小市值（亿）
        'market_cap_max': 999999,           # 最大市值（亿）
        'exclude_st': True,                 # 排除ST股票
        'exclude_bj': False,                # 排除北交所
        'change_pct_min': -10,              # 涨跌幅下限
        'change_pct_max': 10,               # 涨跌幅上限
    }
    """
    if all_stocks is None or all_stocks.empty:
        return None

    df = all_stocks.copy()

    # 排除ST股票
    if conditions.get('exclude_st', True):
        df = df[~df['name'].str.contains('ST|*ST|SST|S*ST', na=False)]

    # 排除北交所
    if conditions.get('exclude_bj', False):
        df = df[~df['code'].str.startswith('8')]
        df = df[~df['code'].str.startswith('4')]

    # PE范围
    if 'pe_min' in conditions:
        try:
            df['pe'] = pd.to_numeric(df['pe'], errors='coerce')
            df = df[(df['pe'] >= conditions['pe_min']) | (df['pe'].isna())]
        except:
            pass
    if 'pe_max' in conditions:
        try:
            df = df[(df['pe'] <= conditions['pe_max']) | (df['pe'].isna())]
        except:
            pass

    # PB范围
    if 'pb_min' in conditions:
        try:
            df['pb'] = pd.to_numeric(df['pb'], errors='coerce')
            df = df[(df['pb'] >= conditions['pb_min']) | (df['pb'].isna())]
        except:
            pass
    if 'pb_max' in conditions:
        try:
            df = df[(df['pb'] <= conditions['pb_max']) | (df['pb'].isna())]
        except:
            pass

    # 价格范围
    if 'price_min' in conditions:
        try:
            df['price'] = pd.to_numeric(df['price'], errors='coerce')
            df = df[df['price'] >= conditions['price_min']]
        except:
            pass
    if 'price_max' in conditions:
        try:
            df = df[df['price'] <= conditions['price_max']]
        except:
            pass

    # 换手率范围
    if 'turnover_min' in conditions:
        try:
            df['turnover'] = pd.to_numeric(df['turnover'], errors='coerce')
            df = df[df['turnover'] >= conditions['turnover_min']]
        except:
            pass
    if 'turnover_max' in conditions:
        try:
            df = df[df['turnover'] <= conditions['turnover_max']]
        except:
            pass

    # 市值范围（亿）
    if 'market_cap_min' in conditions:
        try:
            df['total_market_cap'] = pd.to_numeric(df['total_market_cap'], errors='coerce')
            df = df[df['total_market_cap'] >= conditions['market_cap_min'] * 1e8]
        except:
            pass
    if 'market_cap_max' in conditions:
        try:
            df = df[df['total_market_cap'] <= conditions['market_cap_max'] * 1e8]
        except:
            pass

    # 涨跌幅范围
    if 'change_pct_min' in conditions:
        try:
            df['change_pct'] = pd.to_numeric(df['change_pct'], errors='coerce')
            df = df[df['change_pct'] >= conditions['change_pct_min']]
        except:
            pass
    if 'change_pct_max' in conditions:
        try:
            df = df[df['change_pct'] <= conditions['change_pct_max']]
        except:
            pass

    return df


def sort_and_format(df, sort_by='total_market_cap', ascending=False, top_n=20):
    """排序并格式化输出"""
    if df is None or df.empty:
        print("无符合条件的股票")
        return pd.DataFrame()

    # 排序
    try:
        df[sort_by] = pd.to_numeric(df[sort_by], errors='coerce')
        df = df.sort_values(by=sort_by, ascending=ascending)
    except:
        pass

    # 选择前N只
    result = df.head(top_n)

    # 选择关键列输出
    output_cols = ['code', 'name', 'price', 'change_pct', 'pe', 'pb',
                   'turnover', 'total_market_cap', 'volume_ratio']
    available_cols = [c for c in output_cols if c in result.columns]
    return result[available_cols]


def output_to_csv(df, filename=None):
    """输出到CSV文件"""
    if df is None or df.empty:
        return
    if filename is None:
        filename = f"a_stock_screening_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    df.to_csv(filename, index=False, encoding='utf-8-sig')
    print(f"结果已保存至: {filename}")


def output_to_json(df, filename=None):
    """输出到JSON文件"""
    if df is None or df.empty:
        return
    if filename is None:
        filename = f"a_stock_screening_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    result = df.to_dict(orient='records')
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"结果已保存至: {filename}")


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='A股选股数据获取工具')
    parser.add_argument('--output', '-o', choices=['table', 'csv', 'json'],
                        default='table', help='输出格式')
    parser.add_argument('--top', '-n', type=int, default=20,
                        help='输出前N只股票')
    parser.add_argument('--sort', '-s', default='total_market_cap',
                        help='排序字段')
    parser.add_argument('--desc', '-d', action='store_true', default=True,
                        help='降序排序')

    # 筛选条件
    parser.add_argument('--pe-min', type=float, help='最低市盈率')
    parser.add_argument('--pe-max', type=float, help='最高市盈率')
    parser.add_argument('--pb-min', type=float, help='最低市净率')
    parser.add_argument('--pb-max', type=float, help='最高市净率')
    parser.add_argument('--price-min', type=float, help='最低价格')
    parser.add_argument('--price-max', type=float, help='最高价格')
    parser.add_argument('--turnover-min', type=float, help='最低换手率')
    parser.add_argument('--turnover-max', type=float, help='最高换手率')
    parser.add_argument('--cap-min', type=float, help='最小市值(亿)')
    parser.add_argument('--cap-max', type=float, help='最大市值(亿)')
    parser.add_argument('--change-min', type=float, help='最低涨跌幅')
    parser.add_argument('--change-max', type=float, help='最高涨跌幅')
    parser.add_argument('--include-st', action='store_true',
                        help='包含ST股票')
    parser.add_argument('--include-bj', action='store_true',
                        help='包含北交所股票')

    args = parser.parse_args()

    # 构建筛选条件
    conditions = {}
    if args.pe_min is not None:
        conditions['pe_min'] = args.pe_min
    if args.pe_max is not None:
        conditions['pe_max'] = args.pe_max
    if args.pb_min is not None:
        conditions['pb_min'] = args.pb_min
    if args.pb_max is not None:
        conditions['pb_max'] = args.pb_max
    if args.price_min is not None:
        conditions['price_min'] = args.price_min
    if args.price_max is not None:
        conditions['price_max'] = args.price_max
    if args.turnover_min is not None:
        conditions['turnover_min'] = args.turnover_min
    if args.turnover_max is not None:
        conditions['turnover_max'] = args.turnover_max
    if args.cap_min is not None:
        conditions['market_cap_min'] = args.cap_min
    if args.cap_max is not None:
        conditions['market_cap_max'] = args.cap_max
    if args.change_min is not None:
        conditions['change_pct_min'] = args.change_min
    if args.change_max is not None:
        conditions['change_pct_max'] = args.change_max
    conditions['exclude_st'] = not args.include_st
    conditions['exclude_bj'] = not args.include_bj

    print("正在获取A股数据...")
    stocks = get_all_stocks()
    if stocks is None:
        print("获取数据失败，请检查网络连接！")
        sys.exit(1)

    print(f"共获取 {len(stocks)} 只股票")

    # 筛选
    result = filter_stocks(stocks, conditions)

    if result is None or result.empty:
        print("无符合条件的股票，请放宽筛选条件")
        sys.exit(0)

    print(f"筛选后剩余 {len(result)} 只股票")

    # 排序输出
    output = sort_and_format(result, sort_by=args.sort,
                             ascending=not args.desc, top_n=args.top)

    if args.output == 'csv':
        output_to_csv(output)
    elif args.output == 'json':
        output_to_json(output)
    else:
        # 表格输出
        pd.set_option('display.max_columns', 20)
        pd.set_option('display.width', 200)
        pd.set_option('display.max_colwidth', 10)
        pd.set_option('display.float_format', lambda x: '%.2f' % x)
        print(f"\n前{args.top}只股票（按{args.sort}排序）：")
        print("=" * 120)
        print(output.to_string(index=False))


if __name__ == '__main__':
    # 用法示例：
    # 1. 默认：全部股票按市值排序
    #    python fetch_a_stock_data.py
    #
    # 2. 低估值筛选：PE<15, PB<2, 市值>50亿
    #    python fetch_a_stock_data.py --pe-max 15 --pb-max 2 --cap-min 50
    #
    # 3. 高成长筛选：换手率>2%, PE<40
    #    python fetch_a_stock_data.py --turnover-min 2 --pe-max 40 --sort change_pct
    #
    # 4. 输出到CSV
    #    python fetch_a_stock_data.py --pe-max 20 --pb-max 3 --output csv
    #
    # 5. 排除ST，北交所，输出前30只
    #    python fetch_a_stock_data.py --top 30 --cap-min 100 --cap-max 1000
    main()
