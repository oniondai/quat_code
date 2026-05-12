
# pip install tushare

# In[0]: 初始化

import tushare as ts
import numpy as np
import pandas as pd
# 忽略所有警告
import warnings
warnings.filterwarnings("ignore")

# tushare token：基础账号只有100积分，获取大量数据权限不够。
# 获取大量数据需要至少2000或5000积分的账号token，
# 可以官网充值买高积分token，也可以去第三方平台买，比如某鱼、某宝。
# 比如 某宝店铺【量化数据大全】
# https://shop481189186.taobao.com/?spm=pc_detail.29232929.shop_block.dshopinfo.46767dd6sDkdv3
# 如果token失效，可通过以上链接自行购买token
import tushare as ts
token='2876ea85cb005fb5fa17c809a98174f2d5aae8b1f830110a5ead6211'
pro=ts.pro_api(token)

# In[1]: 1 获取某个时段的交易日列表: pro.trade_cal
# https://tushare.pro/document/2?doc_id=26

# 交易日
since, until = '20230101', '20230831'
trade_day = pro.trade_cal(exchange='', start_date=since, end_date=until)
trade_day = trade_day[trade_day['is_open'] == 1]
print(trade_day)

trade_day = trade_day['cal_date'].tolist()
trade_day = sorted(trade_day)
print(trade_day)

# In[2]: 2 获取某只股票的行情数据：ts.pro_bar
# https://tushare.pro/document/2?doc_id=109

# 上述第三方token的api获取该数据的方式，只有这个api与原版存在不同
df = ts.pro_bar(api=pro, ts_code='000001.SZ', adj='qfq', start_date='20240101',  end_date='20241011')

# 原版token的api获取该数据的方式，
# df = ts.pro_bar(ts_code='000001.SZ', adj='qfq', start_date='20240101',  end_date='20241011')

# In[3]: 3 获取指数行情数据：pro.index_daily 和 ts.pro_bar
# - pro.index_daily: https://tushare.pro/document/2?doc_id=95
# - ts.pro_bar: https://tushare.pro/document/2?doc_id=109

# 第一种方式是采用 pro.index_daily 接口来获取，比如获取上证指数 000001.SH行情
df = pro.index_daily(**{'ts_code': '000001.SH', 'trade_date': "", 'start_date': '20240101', 
                                'end_date': '20240830', 'limit':"", 'offset':""}, 
                     field=['ts_code', 'trade_date', 'close', 'pre_close', 'pct_chg'])  
df.index = pd.to_datetime(df['trade_date'])
df = df.sort_index()

# 第二种方式是采用 ts.pro_bar 接口来获取，两种接口获取的数据是一样的。
df = ts.pro_bar(api=pro, ts_code='000001.SH', asset='I', start_date='20240101', end_date='20240830')
df.index = pd.to_datetime(df['trade_date'])
df = df.sort_index()


# In[4]: 4 获取ETF行情数据：pro.fund_daily
# https://tushare.pro/document/2?doc_id=127

# 红利ETF: 510880.SH
df = pro.fund_daily(ts_code='510880.SH', start_date='20240101', end_date='20240919')

# In[5]: 5 获取国外指数行情数据：pro.index_global
# https://tushare.pro/document/2?doc_id=211

# 获取标普500指数行情
df = pro.index_global(ts_code='SPX', start_date='20240101', end_date='20240331')


# In[6]: 6 获取基本面数据：pro.daily_basic
# https://tushare.pro/document/2?doc_id=32
# 目前可提供的基本面数据包括换手率、量比、市盈率、市净率、市销率、股息率、总股本、总市值等。

# 获取某一日所有股票的基本面数据，包括换手率、市盈率、市净率、股息率等。
df = pro.daily_basic(ts_code='', trade_date='20240726')

# 获取单只股票的历史基本面数据，比如 600230.SH
df = pro.daily_basic(ts_code = '600230.SH', start_date = '20240101',  end_date = '20240901', 
                     fields='trade_date, ts_code, dv_ratio, dv_ttm, total_mv')


# In[7]: 7 获取股票基础信息： pro.stock_basic
# https://tushare.pro/document/2?doc_id=25
# - 包括股票代码、中文名称、上市日期、退市日期等信息

#查询当前所有正常上市交易的股票列表
data = pro.stock_basic(exchange='', list_status='L', 
                       fields='ts_code,symbol,name,area,industry,list_date')

# In[8]: 8 获取历史某一日的全部行情：pro.daily 
# https://tushare.pro/document/2?doc_id=27

# - 可用于获取某一日的全部股票列表。
# - 需要注意的是，pro.daily 获取的行情数据是没有复权的，获取获取复权的数据可用 ts.pro_bar 接口。

# 如获取2024年1月4日的行情数据
df = pro.daily(trade_date='20240104')

# In[9]:9 每日停复牌信息：pro.suspend_d
# https://tushare.pro/document/2?doc_id=214 
# - 可获取每天停牌、复牌股票列表。

# 获取2024年1月4日的停牌股票。S表示停牌，R表示复牌。
df = pro.suspend_d(suspend_type='S', trade_date='20240104')

# In[10]: 10 每日涨跌停价格：pro.stk_limit
# https://tushare.pro/document/2?doc_id=183 
# - 获取每天每只股票的涨停、跌停价格。

df = pro.stk_limit(trade_date='20190625')

# In[11]: 11 获取实时行情数据：ts.realtime_quote
# https://tushare.pro/document/2?doc_id=315
# - 抓取交易日实时行情数据。这个不需要高积分token，数据来自网络，属于爬虫接口。

# 先将自己的token设置给ts，不是pro.
ts.set_token('5154467945318d04b93f4e49e19fa24efcccedae10c8802936aadf47')

#sina数据
df = ts.realtime_quote(ts_code='600000.SH,000001.SZ,000001.SH')

# In[12]: 12 获取公募基金ETF列表：pro.fund_basic
# https://tushare.pro/document/2?doc_id=19
etf_list = pro.fund_basic(market='E', status='L')


# In[13]: 13 获取财务指标数据: pro.fina_indicator
# https://tushare.pro/document/2?doc_id=79
df = pro.fina_indicator(ts_code='600000.SH')
df = pro.fina_indicator_vip(start_date = '20240901', end_date = '20250101')


