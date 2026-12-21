# SQL Query Results - Bluestock Mutual Fund Analytics
Executed `10` queries from `sql/queries.sql` against `bluestock_mf.db`.

## 1. Top 5 funds by AUM
- **Total rows returned:** `5`

```text
amfi_code                                           scheme_name        fund_house category    sub_category  aum_crore
   148568 Mirae Asset Emerging Bluechip Fund - Regular - Growth    Mirae Asset MF   Equity Large & Mid Cap      49046
   120842         Kotak Emerging Equity Fund - Regular - Growth Kotak Mahindra MF   Equity         Mid Cap      47469
   118634        Nippon India Small Cap Fund - Regular - Growth   Nippon India MF   Equity       Small Cap      43630
   149322            DSP Top 100 Equity Fund - Regular - Growth   DSP Mutual Fund   Equity       Large Cap      41828
   102886                   UTI Mid Cap Fund - Regular - Growth   UTI Mutual Fund   Equity         Mid Cap      41728
```

## 2. Average NAV per month per scheme (first 10 rows shown)
- **Total rows returned:** `2120`

```text
amfi_code                               scheme_name   month  avg_nav  trading_days
   100016 HDFC Top 100 Fund - Regular Plan - Growth 2022-01   512.54            21
   100016 HDFC Top 100 Fund - Regular Plan - Growth 2022-02   513.93            20
   100016 HDFC Top 100 Fund - Regular Plan - Growth 2022-03   522.58            23
   100016 HDFC Top 100 Fund - Regular Plan - Growth 2022-04   525.63            21
   100016 HDFC Top 100 Fund - Regular Plan - Growth 2022-05   504.31            22
   100016 HDFC Top 100 Fund - Regular Plan - Growth 2022-06   465.14            22
   100016 HDFC Top 100 Fund - Regular Plan - Growth 2022-07   436.75            21
   100016 HDFC Top 100 Fund - Regular Plan - Growth 2022-08   421.33            23
   100016 HDFC Top 100 Fund - Regular Plan - Growth 2022-09   422.18            22
   100016 HDFC Top 100 Fund - Regular Plan - Growth 2022-10   431.42            21
```

## 3. SIP inflow YoY growth (last 12 rows shown)
- **Total rows returned:** `48`

```text
     month  sip_inflow_crore  yoy_growth_pct  calculated_yoy_growth_pct
2025-01-01             26400           40.14                      40.14
2025-02-01             25999           35.50                      35.50
2025-03-01             25926           27.27                      27.27
2025-04-01             26632           30.73                      30.73
2025-05-01             26688           25.52                      25.52
2025-06-01             27274           28.28                      28.28
2025-07-01             28464           22.00                      22.00
2025-08-01             28265           20.04                      20.04
2025-09-01             29361           19.80                      19.80
2025-10-01             29529           16.61                      16.61
2025-11-01             30200           19.27                      19.27
2025-12-01             31002           17.17                      17.17
```

## 4. Transactions by state
- **Total rows returned:** `12`

```text
         state  tx_count  total_amount_inr  avg_amount_inr
        Punjab      2965       315780459.0       106502.68
    Tamil Nadu      2806       315177237.0       112322.61
Madhya Pradesh      2931       308312493.0       105190.21
     Rajasthan      2577       298645822.0       115888.95
       Gujarat      2780       298358940.0       107323.36
   West Bengal      2748       297182514.0       108145.02
     Telangana      2718       290219284.0       106776.78
         Delhi      2677       289633404.0       108193.28
 Uttar Pradesh      2695       285368873.0       105888.26
       Haryana      2736       279634354.0       102205.54
     Karnataka      2621       273753570.0       104446.23
   Maharashtra      2524       269513480.0       106780.30
```

## 5. Funds with expense_ratio_pct < 1.0
- **Total rows returned:** `14`

```text
amfi_code                                          scheme_name               fund_house category    plan  expense_ratio_pct
   118636 Nippon India Gilt Securities Fund - Regular - Growth          Nippon India MF     Debt Regular               0.55
   100025         HDFC Short Term Debt Fund - Regular - Growth         HDFC Mutual Fund     Debt Regular               0.56
   120844                 Kotak Liquid Fund - Regular - Growth        Kotak Mahindra MF     Debt Regular               0.60
   119552             SBI Bluechip Fund - Direct Plan - Growth          SBI Mutual Fund   Equity  Direct               0.66
   119599            SBI Small Cap Fund - Direct Plan - Growth          SBI Mutual Fund   Equity  Direct               0.72
   118633        Nippon India Large Cap Fund - Direct - Growth          Nippon India MF   Equity  Direct               0.72
   120507             ICICI Pru Liquid Fund - Regular - Growth      ICICI Prudential MF     Debt Regular               0.74
   119093                 Axis Bluechip Fund - Direct - Growth         Axis Mutual Fund   Equity  Direct               0.75
   119120         SBI Magnum Gilt Fund - Regular Plan - Growth          SBI Mutual Fund     Debt Regular               0.77
   125498    HDFC Mid-Cap Opportunities Fund - Direct - Growth         HDFC Mutual Fund   Equity  Direct               0.78
   101208                  ABSL Liquid Fund - Regular - Growth Aditya Birla Sun Life MF     Debt Regular               0.79
   120504            ICICI Pru Bluechip Fund - Direct - Growth      ICICI Prudential MF   Equity  Direct               0.80
   118635                       Nippon India ETF Nifty 50 BeES          Nippon India MF   Equity  Direct               0.89
   125497             HDFC Top 100 Fund - Direct Plan - Growth         HDFC Mutual Fund   Equity  Direct               0.92
```

## 6. Category-wise average Sharpe, 3yr return & max drawdown
- **Total rows returned:** `12`

```text
       category  num_schemes  avg_sharpe_ratio  avg_return_3yr_pct  avg_max_drawdown_pct
         Liquid            3             6.333                6.33                 -3.36
 Short Duration            1             1.840                7.37                 -6.01
           Gilt            2             1.425                5.69                 -2.26
          Value            1             0.980               14.76                -21.89
      Flexi Cap            2             0.970               15.50                -15.82
          Index            1             0.930               12.10                -24.42
      Large Cap           14             0.928               12.99                -21.46
Large & Mid Cap            1             0.910               14.56                -33.15
      Index/ETF            1             0.910               11.77                -26.75
        Mid Cap            7             0.871               16.59                -23.21
      Small Cap            6             0.870               21.69                -20.68
           ELSS            1             0.800               13.58                -22.62
```

## 7. T30 vs B30 city-tier breakdown
- **Total rows returned:** `2`

```text
city_tier  tx_count  total_amount_inr  pct_share_value
      T30     21719      2319254790.0            65.86
      B30     11059      1202325640.0            34.14
```

## 8. Top sectors in equity portfolios
- **Total rows returned:** `14`

```text
        sector  holdings_count  avg_weight_pct  total_market_value_cr
       Banking              60           10.87               62840.29
            IT              40           11.39               38477.11
        Pharma              38           10.72               34606.10
    Automobile              33            9.81               34296.97
     Utilities              24           11.06               25108.63
Infrastructure              22            8.73               22433.39
          FMCG              21           10.91               21151.15
       Telecom              15            9.71               16051.45
        Energy              13            9.07               15286.54
   Diversified              14           12.09               13897.79
        Cement              12            8.75               11611.97
        Paints              10            8.99               10612.07
Consumer Goods               9           14.18                9859.70
          NBFC              11           10.83                8615.46
```

## 9. KYC pending rate by state
- **Total rows returned:** `12`

```text
         state  total_tx  pending_tx  kyc_pending_pct
        Punjab      2965         280             9.44
     Rajasthan      2577         225             8.73
     Telangana      2718         231             8.50
     Karnataka      2621         218             8.32
 Uttar Pradesh      2695         224             8.31
   West Bengal      2748         227             8.26
       Haryana      2736         213             7.79
Madhya Pradesh      2931         226             7.71
   Maharashtra      2524         193             7.65
    Tamil Nadu      2806         211             7.52
         Delhi      2677         189             7.06
       Gujarat      2780         195             7.01
```

## 10. AMC scheme count & latest AUM
- **Total rows returned:** `10`

```text
latest_date               fund_house  aum_lakh_crore  aum_crore  reported_total_schemes  tracked_schemes_in_db
 2025-12-31          SBI Mutual Fund           12.50    1250000                     186                      5
 2025-12-31      ICICI Prudential MF           10.74    1074000                     216                      5
 2025-12-31         HDFC Mutual Fund            9.30     930000                     195                      5
 2025-12-31          Nippon India MF            7.00     700000                     177                      5
 2025-12-31        Kotak Mahindra MF            5.80     580000                     168                      4
 2025-12-31 Aditya Birla Sun Life MF            4.60     460000                     199                      3
 2025-12-31          UTI Mutual Fund            4.10     410000                     142                      3
 2025-12-31         Axis Mutual Fund            3.50     350000                      95                      4
 2025-12-31           Mirae Asset MF            2.90     290000                      56                      3
 2025-12-31          DSP Mutual Fund            2.30     230000                      88                      3
```
