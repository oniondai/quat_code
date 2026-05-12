
# 教程简介：

本教程实例针对聚宽上一个流行的小市值策略，将策略本地化，并且用backtrader来实现本地回测，无需依托第三方平台。只需安装好相应的Python包便可在本地一键运行，方便进行研究和指导实际交易。

- **该策略聚宽链接**：https://www.joinquant.com/post/40004 。原文内容已经被作者删了，不过可以从评论区找到策略的变体。策略微信介绍如下：[量化交易野路子：菜场大妈选股策略（10年100倍）](
  https://mp.weixin.qq.com/s?__biz=MzkyODI5ODcyMA==&mid=2247485305&idx=1&sn=eb63adecb80b44b8ee57d050495da51c&chksm=c312b38299494ecaba89a36a3f1a0580f7180be833f84a036d0811537671621801015161e6ec&mpshare=1&scene=1&srcid=02214BsSNXCJsw84VzCPhYy1&sharer_shareinfo=206ad8df7f06d14e8c7eccce25b2c944&sharer_shareinfo_first=206ad8df7f06d14e8c7eccce25b2c944&exportkey=n_ChQIAhIQNzDo78ihi4rvaYoamQzUxhLyAQIE97dBBAEAAAAAAHGnExGZP1oAAAAOpnltbLcz9gKNyK89dVj0EIorG%2BpRAX181jP3Ykemtd%2BGCP5Yfs0XCKc3UtQQtyDf9y6NBJkX2mheMfhFfLal0AOYUm1%2BNr8f3EVKv10VROIjzigDMh4R1P0tpGfoWM87jV0qRYt0A80gVUG%2BqecIQye7mJHVShqtG4eiGkSSiFc1M8Yt4RVyobXRx%2Bc9qcIFfnlP%2BR4y48sb%2FI%2BA2X7fufZg%2BbEP4Jvt4SIOK8qqnEEOVpwogrPKFucf9snywm9k5HLfVWv%2BECD07JramZq12pKtqprEsoJHPd9n&acctmode=0&pass_ticket=4HaUFGnfME0V6d%2FAH8%2Bt0zSCW4ieOxA7sPkJ4ZRCiRxQ%2BTe8yHhLW%2FyH3oHdXEQm&wx_header=0#rd)。

- 该策略结构比较简单，挑选高股息率的小市值股票，同时将选取的股票价格控制在一定范围以下，比如9元以下。该策略其实没有很强的逻辑性，大概是利用小市值股票容易被炒作的特点。小市值、低价就决定了这些股票不需要太多的资金，就可以将他的股价抬高，是炒作的不二选择。不过炒起来容易掉下来也快，稍微一点资金出逃，股价就容易狂跌（参考2024年年初行情）。

- **数据主要来源**：Tushare，获取基本面、行情、涨跌停价、停牌、ST等数据。已内嵌在代码中，策略需要的大部分数据都可以通过Tushare自动下载。不过受Tushare获取数据量的限制，回测需要的全A行情数据需要另外的接口来下载（需找我更新）。


- 教程包含两个脚本：[1] `1_小市值策略_每日选股.py`；[2] `2_小市值策略_回测.py`。

    1. `1_小市值策略_每日选股.py`: 主要策略逻辑，计算每日需要持有哪些股票。
    2. `2_小市值策略_回测.py`： 对策略进行回测。





# 怎么使用：


1. 将 Terminal 工作路径切换到当前文件夹。

2. 安装所需要的Python包，以下两种方法选其中一种来进行安装。


    - **方法一：** 使用 `conda` 安装。该方法会新建一个名为 `quant_test` 的Python环境，Python版本为3.9。后续代码需要在该环境下运行。这个方法需要电脑安装过 `anaconda` 环境管理器。`anaconda` 具体安装方法可参考：https://blog.csdn.net/VA_AV/article/details/138926547 。 

        ```terminal
        conda env create -f requirements/environment.yml
        ```

        如果配置环境时发现下载太慢，可以试试从内地镜像源安装试试：
        ```terminal
        conda env create -f requirements/environment_m.yml
        ```

      安装视频讲解：[用conda配置Backtrader运行环境](https://www.bilibili.com/video/BV11SADepER8/?share_source=copy_web)

    - **方法二：** 使用 `pip` 安装。该方法直接在当前Python环境下安装所需要的Python包。需要注意的是，有些包很久没有更新，不能兼容较高版本的Python。如果当前Python的版本高于3.11，则需要先降低Python版本，再安装所需要的Python包。一般采用3.9、3.10的Python。


        ```terminal
        pip install -r requirements/requirements.txt
        ```

        如果配置环境时发现下载太慢，可以试试从内地镜像源安装试试：
        ```terminal
        pip install -r requirements/requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
        ```
      安装视频讲解：[用pip配置Backtrader运行环境](https://www.bilibili.com/video/BV1tyADedECr/?share_source=copy_web)        

3. 运行 `1_小市值策略_每日选股.py`可输出每日选股结果，并将每日选股文件保存在本地。


   <div style="text-align: center;">
       <img src="images/image1.png" alt="选股结果" />
   </div>

4. 运行 `2_小市值策略_回测.py` 读取每日选股文件，对策略历史表现进行回测。

   <div style="text-align: center;">
       <img src="images/image2.png" alt="选股结果" />
   </div>

   <div style="text-align: center;">
       <img src="images/回测结果.png" alt="回测" />
   </div>








