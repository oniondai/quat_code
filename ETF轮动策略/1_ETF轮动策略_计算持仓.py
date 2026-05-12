
import pandas as pd
import numpy as np
import pickle
import math

# tushare token：基础账号只有100积分，获取大量数据权限不够。
# 获取大量数据需要至少2000或5000积分的账号token，
# 可以官网充值买高积分token，也可以去第三方平台买，比如某鱼、某宝。
# 比如 某宝店铺【量化数据大全】
# https://shop481189186.taobao.com/?spm=pc_detail.29232929.shop_block.dshopinfo.46767dd6sDkdv3
import tushare as ts
token='2876ea85cb005fb5fa17c809a98174f2d5aae8b1f830110a5ead6211'
pro=ts.pro_api(token)

if __name__ == '__main__':

    # 起止日期，这里的起止日期可以根据需要进行修改
    start_date, end_date = '20170101', '20250324'
    # RSRS计算回归时回溯的天数
    reg_num = 25  
    # 上证180ETF: 510180.SH； 创业板ETF: 159915.SZ； 纳指ETF: 513100.SH； 黄金ETF: 518880.SH
    etf_libs = ['510180.SH', '159915.SZ', '513100.SH', '518880.SH']
    # 更新ETF的行情数据，数据源是Tushare
    df_all = []
    for code in etf_libs:
        df = pro.fund_daily(ts_code=code, start_date=start_date, end_date=end_date, adj='qfq')
        df = df.sort_values(by='trade_date').ffill()
        df_all.append(df)
        df.to_csv('data_ts/'+ code + '.csv')
    df_all = pd.concat(df_all)   
    
    # open interest 是backtrader回测时需要输入的变量 
    # open interest: 期权、期货交易的相关概念，对股票不适用，因此这里我们直接置为NaN就行。
    df_all['openinterest'] = np.nan
    df_all.rename(columns={'vol': 'volume'}, inplace=True) # 改名以满足backtrader要求
    df_all['trade_date'] = pd.to_datetime(df_all['trade_date'])
    df_all = df_all.set_index(['ts_code','trade_date'])
    df_all = df_all.sort_index()
    
    # 将数据修改成backtrader需要的格式
    df_bt = {}
    for code in etf_libs:
        df_temp = df_all.loc[code]
        df_temp = df_temp.sort_index().ffill()
        df_bt[code] = df_temp
    with open('data_ts/daily_data_ETF_bt.pkl', "wb") as file:
        pickle.dump(df_bt, file) 
    print('更新数据完成')
       
    # 交易日列表
    trade_day = pro.trade_cal(exchange='', start_date=start_date, end_date=end_date)
    trade_day = trade_day[trade_day['is_open'] == 1]
    trade_day = trade_day.sort_values(by='cal_date', ascending=True)    
    trade_day = pd.to_datetime(trade_day['cal_date']).tolist()
   
    # 计算每天需要买入的ETF
    close = df_all['close'].swaplevel('ts_code', 'trade_date').unstack().sort_index().ffill()
    close = close.reindex(index = trade_day)
    
    # 计算每一天四只ETF的得分，持仓得分最高的ETF
    etf_tohold = pd.Series(index = trade_day, dtype = str)
    for idx, day in enumerate(close.index):
        if idx < reg_num: continue
        scores = pd.Series(index = close.columns, dtype = 'float64')
        for stk in close.columns:
            temp_close = close.iloc[idx-reg_num: idx][stk]
            y =  np.log(temp_close)
            x =  np.arange(y.size)
            slope, intercept = np.polyfit(x, y, 1)
            annualized_returns = math.pow(math.exp(slope), 250) - 1
            r_squared = 1 - (sum((y - (slope * x + intercept))**2) / ((len(y) - 1) * np.var(y, ddof=1)))
            scores[stk] = annualized_returns * r_squared 
        etf_tohold[day] = scores.idxmax()
        print(day, scores.idxmax())
        
    # 保存每天需要持仓的ETF
    etf_tohold.to_pickle('data_ts/etf_tohold.pkl')
