
import pickle
import pandas as pd
import datetime
import os

# tushare token：基础账号只有100积分，获取大量数据权限不够。
# 获取大量数据需要至少2000或5000积分的账号token，
# 可以官网充值买高积分token，也可以去第三方平台买，比如某鱼、某宝。
# 比如 某宝店铺【量化数据大全】
# https://shop481189186.taobao.com/?spm=pc_detail.29232929.shop_block.dshopinfo.46767dd6sDkdv3
# 如果token失效，需自行购买token。
import tushare as ts
ts.set_token('5154467945318d04b93f4e49e19fa24efcccedae10c8802936aadf47')
token='2876ea85cb005fb5fa17c809a98174f2d5aae8b1f830110a5ead6211'
pro=ts.pro_api(token)

# 过滤科创、北交、三板、创业板等板块股票
# [1] 三板股票：股票代码以4开头; [2] 北交所：以8开头; 
# [3] 科创板：以688开头; [4] 创业板：以300开头、301开头
def filter_stocks(stock_list):
    for stock in stock_list[:]:
        if stock[0] == '4' or stock[0] == '8' or stock[:3] == '688' or \
            stock[:3] == '300' or stock[:3] == '301':
            stock_list.remove(stock)
    return stock_list

# 获取每日的ST、*ST股票列表
def get_st(trade_date):
    # 获取三年前日期，因为ST最多3年
    start_date = (datetime.datetime.strptime(trade_date,'%Y%m%d') - \
                  datetime.timedelta(days=365*3)).strftime('%Y%m%d')
    # 获取三年内所有更名记录
    df = pro.namechange(start_date=start_date,end_date=trade_date, \
                        fields='ts_code,name,start_date,end_date,ann_date,change_reason')
    # 筛选更名原因为ST或*ST的记录，去掉结束日期重复为None的
    df = df[(df['change_reason']=='ST') | (df['change_reason']=='*ST')] \
        .sort_values(by='end_date',ascending=True).drop_duplicates(subset=['ts_code','start_date'],keep='first')
    # 筛选目标日期在ST时间段的记录
    result = df[(df.start_date<=trade_date)&((df.end_date>=trade_date)|(df.end_date.isna()))]
    return result

# 去掉ST、*ST、停牌、退市股票
def filter_st_suspend_delist_stocks(stock_list, trade_date):
    # 删除ST， *ST
    file_name = 'data/st/' + trade_date + '.pkl'
    if os.path.exists(file_name):
        stk_st = pd.read_pickle(file_name)
    else:
        stk_st = get_st(trade_date)
        if len(stk_st) > 0: stk_st.to_pickle(file_name)  
    stk_st = stk_st.ts_code.tolist()
    stock_list = [stk for stk in stock_list if stk not in stk_st]
    
    # 删除停牌股票
    file_name = 'data/suspend_d/' + trade_date + '.pkl'
    if os.path.exists(file_name):
        stk_suspend = pd.read_pickle(file_name)
    else:
        stk_suspend = pro.suspend_d(suspend_type='S', trade_date=trade_date)
        if len(stk_suspend) > 0: stk_suspend.to_pickle(file_name)  
    stk_suspend = stk_suspend.ts_code.tolist()
    stock_list = [stk for stk in stock_list if stk not in stk_suspend]
        
    # 删除退市股票, 以今日交易量为0作为判定标准
    file_name = 'data/daily/' + trade_date + '.pkl'
    if os.path.exists(file_name):
        temp = pd.read_pickle(file_name)
    else:    
        temp = pro.daily(trade_date=trade_date) 
        if len(temp) > 0: temp.to_pickle(file_name) 

    temp = temp.set_index(['ts_code'])
    temp = temp.reindex(index=stock_list)
    temp = temp[temp['vol'] == 0]
    stock_list = [stk for stk in stock_list if stk not in temp.index]
    return stock_list

# 过滤掉当日涨停、跌停的股票
def filter_limitup_limitdown_stock(stock_list, trade_date):
    file_name = 'data/daily/' + trade_date + '.pkl'
    if os.path.exists(file_name):
        df_price = pd.read_pickle(file_name)
    else:        
        df_price = pro.daily(trade_date=trade_date)
        if len(df_price) > 0: df_price.to_pickle(file_name)  
    df_price = df_price.set_index(['ts_code'])
    
    file_name = 'data/stk_limit/' + trade_date + '.pkl'
    if os.path.exists(file_name):
        df_limit = pd.read_pickle(file_name)
    else:
        df_limit = pro.stk_limit(trade_date = trade_date)    
        if len(df_limit) > 0: df_limit.to_pickle(file_name) 
    df_limit = df_limit.set_index(['ts_code'])
    
    df_limit = df_limit.reindex(index = df_price.index)
    stk_limitupdown = []
    stocks = df_price.index.tolist()
    stk_limitupdown = [stk for stk in stocks if \
                       df_price.loc[stk, 'close'] == df_limit.loc[stk, 'up_limit']\
                           or df_price.loc[stk, 'close'] == df_limit.loc[stk, 'down_limit']]
    stock_list = [stk for stk in stock_list if stk not in stk_limitupdown] 
    return stock_list

# 过滤掉股价高的股票： close>=9 and close<=2
def filter_highprice_stock(stock_list, trade_date):
    # 当前日期
    current_date = datetime.datetime.now().strftime("%Y%m%d")
    if trade_date != current_date: # 如果不为current date，则直接获取历史行情即可
        file_name = 'data/daily/' + trade_date + '.pkl'
        if os.path.exists(file_name):
            df_price = pd.read_pickle(file_name)
        else:
            df_price = pro.daily(trade_date = day) 
            if len(df_price) > 0: df_price.to_pickle(file_name)  
    
        df_price = df_price.set_index(['ts_code'])
        df_price = df_price.reindex(index = stock_list)
        stock_list = [stk for stk in stock_list if df_price.loc[stk, 'open'] >= 2]
        stock_list = [stk for stk in stock_list if df_price.loc[stk, 'open'] < 9]
    else: # 如果为current date，则需要获取实时行情
        merged_stocks = ','.join(stock_list)
        df_price = ts.realtime_quote(ts_code=merged_stocks)
        df_price.index = df_price['TS_CODE']
        stock_list = [stk for stk in stock_list if df_price.loc[stk, 'PRICE'] >= 2]
        stock_list = [stk for stk in stock_list if df_price.loc[stk, 'PRICE'] < 9]
        
    return stock_list

# 根据股息率和市值选取今天该买的股票
# 传入前一天的基本面数据，因为今天的选股是根据昨天的基本面数据来的
def stk_select(day, pre_day, bnd_frac = 0.25):
    # 判断基本面数据是否存在，如果不存在，就重新获取
    file_name = 'data/daily_basic/' + pre_day + '.pkl'
    if os.path.exists(file_name):
        df = pd.read_pickle(file_name)
    else:
        try:
            df = pro.daily_basic(ts_code = '', 
                                 trade_date = pre_day,
                                 fields='trade_date,ts_code,dv_ratio,dv_ttm,total_mv,close')  
            assert len(df) != 0, print('基本面数据获取错误，df length is 0.')
            if len(df) > 0: df.to_pickle(file_name)  
        except:
            print(pre_day, '获取基本面数据失败')
            return        
    stock_list = df['ts_code'].tolist()

    # 剔除一些不需要板块的股票： 创业板、科创板、北交所、三板
    stock_list = filter_stocks(stock_list)  
    df = df.set_index(['ts_code'])
    df = df.reindex(index=stock_list)
    
    # 将股票列表按照股息率由高到低的顺序排列
    df = df.sort_values(by='dv_ratio', ascending = False)
    # 取股息率最高的一部分股票用于选股
    df = df[:int(bnd_frac*len(df))]    
    # 将股票列表按照市值由低到高的顺序排列
    df = df.sort_values(by='total_mv', ascending = True)
    stock_list = df.index.tolist()    
    
    # 过滤ST、停牌、退市的股票
    stock_list = filter_st_suspend_delist_stocks(stock_list, day)   
    # 过滤今天涨停、跌停的股票  
    stock_list = filter_limitup_limitdown_stock(stock_list, day)
    # 过滤高股价股票
    stock_list = filter_highprice_stock(stock_list, day)    
    assert len(stock_list) != 0, print('stock list length is 0')
    
    # 保存今日选股结果文件
    file_name_stk = 'data/每日选股/' + day + '_stks.pkl'
    with open(file_name_stk, 'wb') as file:
        pickle.dump(stock_list, file)    
    return stock_list


if __name__ == '__main__':

    # 起止日期，这里可以根据进行修改
    since, until = '20250329', '20250405'

    trade_day = pro.trade_cal(exchange='', start_date=since, end_date = until)
    trade_day = trade_day[trade_day['is_open'] == 1]
    trade_day = trade_day.sort_values(by='cal_date', ascending = True)
    
    for i, day in enumerate(trade_day['cal_date']):
        # 选股
        pre_day = trade_day.iloc[i]['pretrade_date']
        stock_list = stk_select(day, pre_day) # 选股结果
        
        # 打印前10支应该买入的股票，获取他们的中文名称
        file_name = 'data/stock_basic/' + day + '.pkl'
        if os.path.exists(file_name):
            df = pd.read_pickle(file_name)
        else:
            df = pro.stock_basic(exchange='', list_status='L', 
                               trade_date = day,
                               fields='ts_code,symbol,name,area,industry,list_date')
            if len(df) > 0: df.to_pickle(file_name)     
        
        long_list = stock_list[:10]
        stock_name = []
        for stk in long_list:
            name = df[df['ts_code']==stk]['name']
            stock_name.append(name.values[0])
    
        # 打印结果
        print(day, '应该买入的股票：')
        print(long_list)
        print(stock_name)
