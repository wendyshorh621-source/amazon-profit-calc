# Amazon Profit & ACOS Calculator

A small, dependency-free Python toolkit for Amazon marketplace sellers.
It answers the questions that decide whether a product actually makes
money — before you order stock or switch on ads:

- **Unit profit & margin** after referral fee, FBA fee, landed cost and VAT
- **Break-even ACOS** — the advertising cost of sale at which profit hits zero
- **Target ACOS** — the ACOS that still leaves your chosen net margin
- **Max CPC** — the most you can pay per click at a given conversion rate
- **Max landed cost** — the highest product cost that still hits your
  margin target (a hard ceiling for supplier negotiations)

Built by an Amazon UK seller who got tired of spreadsheets that quietly
ignore VAT. Referral fees are charged on the VAT-inclusive price in the
UK/EU, and this calculator models that correctly.

## Quick start

No installation needed — Python 3.10+ standard library only.

```bash
# Unit profit, margin and break-even ACOS for a £18.99 product
python3 amazon_profit_calc.py profit \
  --price 18.99 --referral-pct 15 --fba-fee 3.42 \
  --landed-cost 4.10 --vat-rate 0.20
```

```json
{
  "price": 18.99,
  "net_price_ex_vat": 15.82,
  "referral_fee": 2.85,
  "fba_fee": 3.42,
  "landed_cost": 4.1,
  "other_fees": 0.0,
  "unit_profit_before_ads": 5.46,
  "margin_before_ads": 0.3448,
  "breakeven_acos": 0.2873
}
```

So this product can spend up to **28.7% ACOS** before it stops making
money. Running ads at 15% ACOS? Add `--acos 0.15` to see the profit
left after advertising.

```bash
# Most you can pay per click at a 20% conversion rate
python3 amazon_profit_calc.py max-cpc \
  --price 18.99 --referral-pct 15 --fba-fee 3.42 \
  --landed-cost 4.10 --vat-rate 0.20 --conversion-rate 0.20

# Highest landed cost that still leaves a 25% pre-ad margin
python3 amazon_profit_calc.py max-cost \
  --price 18.99 --referral-pct 15 --fba-fee 3.42 \
  --vat-rate 0.20 --target-margin 0.25
```

## Use as a library

```python
from amazon_profit_calc import ProductEconomics, max_landed_cost

item = ProductEconomics(
    price=18.99, referral_fee_pct=15, fba_fee=3.42,
    landed_cost=4.10, vat_rate=0.20,
)
item.unit_profit        # profit per unit before ads
item.breakeven_acos     # ACOS where profit = 0
item.target_acos(0.10)  # ACOS that leaves a 10% net margin
item.max_cpc(0.20)      # max CPC at 20% conversion rate
```

## Notes for sellers

- **Break-even ACOS = unit profit ÷ price.** If your ACOS is below it,
  ads are profitable; above it, every ad order loses money. A "good"
  ACOS is not a universal number — it depends entirely on your margin.
- **VAT matters.** On a £18.99 UK sale, £3.16 is VAT, not revenue.
  Margin and ACOS targets computed on the gross price overstate what
  you can afford to spend.
- **Landed cost** should include purchase price, inbound shipping,
  duties and prep — everything it takes to get one unit into FBA.

## Tests

```bash
python3 -m unittest discover -s tests
```

## License

MIT — see [LICENSE](LICENSE).

---

# 中文说明

一个零依赖的亚马逊卖家利润与 ACOS 计算工具（Python 3.10+ 标准库），
解决下单和开广告前最关键的几个问题：

- **单件利润与利润率**：扣除佣金、FBA 费、到岸成本和 VAT 后还剩多少
- **盈亏平衡 ACOS**：广告花到多少利润归零
- **目标 ACOS**：想留住某个净利率，ACOS 最多能跑到多少
- **最高 CPC**：给定转化率，每次点击最多能出多少钱
- **最高到岸成本**：想达到目标利润率，进货价的上限是多少（跟供应商谈价的硬线）

英国/欧盟站佣金按含 VAT 的售价收取，本工具按此口径计算。
用法见上方英文 Quick start，三个子命令：`profit`、`max-cpc`、`max-cost`。
