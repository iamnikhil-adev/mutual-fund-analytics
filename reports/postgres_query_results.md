# PostgreSQL Query Results

Run on PostgreSQL 17.12 with `python scripts/load_postgres.py`.

## Q1. Which fund house gained the most market share, and how did its rank change?

```text
              fund_house share_2022_pct share_2025_pct change_points  rank_2022  rank_2025
         Nippon India MF            8.9           11.2           2.2          5          4
     ICICI Prudential MF           15.4           17.1           1.7          2          2
          Mirae Asset MF            3.5            4.6           1.1         10          9
        HDFC Mutual Fund           14.4           14.8           0.4          3          3
       Kotak Mahindra MF            8.9            9.2           0.3          5          5
         DSP Mutual Fund            3.6            3.7           0.0          9         10
         SBI Mutual Fund           20.0           19.9          -0.1          1          1
         UTI Mutual Fund            7.6            6.5          -1.1          8          7
Aditya Birla Sun Life MF            9.2            7.3          -1.9          4          6
        Axis Mutual Fund            8.3            5.6          -2.7          7          8
```

## Q2. What does a typical SIP look like in each age group?

```text
age_group  sips mean_inr  median_inr  p90_inr
    18-25  2949    10953      5020.0  29172.2
    26-35  8063    10987      5070.0  28839.8
    36-45  4926    10886      5250.0  28319.5
    46-55  2300    11137      5136.0  28466.1
      56+  1478    11575      5420.5  40360.4
```

## Q3. How much do investors in each state add after redemptions?

```text
         state invested_crore redeemed_crore redeemed_pct
   West Bengal          17.86          11.86         66.4
    Tamil Nadu          19.61          11.91         60.7
     Karnataka          17.21          10.16         59.1
 Uttar Pradesh          18.31          10.22         55.8
     Rajasthan          19.20          10.66         55.5
        Punjab          20.43          11.15         54.6
       Haryana          18.15           9.81         54.1
         Delhi          19.18           9.78         51.0
Madhya Pradesh          20.45          10.38         50.8
     Telangana          19.30           9.73         50.4
       Gujarat          19.93           9.90         49.7
   Maharashtra          18.07           8.88         49.2
```

## Q4. Which investors have waited longest since their last SIP, compared with their usual gap?

```text
investor_id  sips usual_gap_days  days_since_last times_usual_gap
  INV004701     7             20              365            18.3
  INV001822     6             20              341            17.2
  INV002705     8             23              256            11.3
  INV004134     6             35              333             9.4
  INV000624     7             32              295             9.3
  INV003828     7             31              276             9.0
  INV002037     6             33              286             8.6
  INV002464     6             35              287             8.1
  INV004542     7             34              267             7.9
  INV004246     7             34              262             7.7
```

## Q5. Which scheme led each fund house over the last year of NAV data?

```text
              fund_house                                        scheme_name one_year_return_pct
Aditya Birla Sun Life MF      ABSL Frontline Equity Fund - Regular - Growth                47.9
        Axis Mutual Fund                Axis Midcap Fund - Regular - Growth                22.3
         DSP Mutual Fund              DSP Small Cap Fund - Regular - Growth                65.1
        HDFC Mutual Fund HDFC Mid-Cap Opportunities Fund - Regular - Growth                53.2
     ICICI Prudential MF  ICICI Pru Value Discovery Fund - Regular - Growth                41.8
       Kotak Mahindra MF             Kotak Flexicap Fund - Regular - Growth                26.7
          Mirae Asset MF      Mirae Asset Tax Saver Fund - Regular - Growth                39.8
         Nippon India MF     Nippon India Large Cap Fund - Regular - Growth                34.0
         SBI Mutual Fund         SBI Small Cap Fund - Regular Plan - Growth                82.8
         UTI Mutual Fund         UTI Nifty 50 Index Fund - Regular - Growth                20.2
```

## Q6. How quickly is the three-month average SIP inflow growing?

```text
  month  sip_inflow_crore three_month_average growth_on_last_year_pct
2025-12             31002               30244                    17.2
2025-11             30200               29697                    19.3
2025-10             29529               29052                    16.6
2025-09             29361               28697                    19.8
2025-08             28265               28001                    20.0
2025-07             28464               27475                    22.0
2025-06             27274               26865                    28.3
2025-05             26688               26415                    25.5
2025-04             26632               26186                    30.7
2025-03             25926               26108                    27.3
2025-02             25999               26286                    35.5
2025-01             26400               26060                    40.1
```
