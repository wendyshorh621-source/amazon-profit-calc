#!/usr/bin/env python3
"""Amazon seller profit & ACOS calculator.

A small, dependency-free toolkit for Amazon marketplace sellers to answer
the questions that decide whether a product makes money:

* What is my per-unit profit and margin?
* What is my break-even ACOS (the advertising cost of sale at which
  profit hits zero)?
* What ACOS should I target to keep a chosen net margin?
* What is the most I can pay per click (max CPC) at a given conversion rate?
* What is the most I can pay for the product itself (max landed cost)
  and still hit my margin target?

All money inputs are in the same currency (GBP, USD, EUR, ...). Referral
fees are expressed as a percentage of the selling price. VAT handling is
optional: pass ``vat_rate`` (e.g. 0.20 for UK standard rate) when the
selling price is VAT-inclusive and you want profit computed on the
VAT-exclusive amount, which is how UK/EU sellers usually look at it.

Usage as a library::

    from amazon_profit_calc import ProductEconomics

    item = ProductEconomics(
        price=18.99, referral_fee_pct=15, fba_fee=3.42,
        landed_cost=4.10, vat_rate=0.20,
    )
    print(item.unit_profit)        # profit before advertising
    print(item.breakeven_acos)     # ACOS where profit = 0
    print(item.target_acos(0.10))  # ACOS that leaves a 10% net margin
    print(item.max_cpc(0.20))      # max CPC at 20% conversion rate

Usage as a CLI::

    python3 amazon_profit_calc.py profit --price 18.99 --referral-pct 15 \
        --fba-fee 3.42 --landed-cost 4.10 --vat-rate 0.20
    python3 amazon_profit_calc.py max-cpc --price 18.99 --referral-pct 15 \
        --fba-fee 3.42 --landed-cost 4.10 --conversion-rate 0.20
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass


@dataclass
class ProductEconomics:
    """Per-unit economics of one Amazon product.

    Attributes:
        price: Selling price paid by the customer (VAT-inclusive if
            ``vat_rate`` is set).
        referral_fee_pct: Amazon referral fee as a percentage of the
            selling price (e.g. 15 for 15%).
        fba_fee: Fulfilment fee per unit (FBA fee, or your own
            pick/pack/postage cost for merchant-fulfilled orders).
        landed_cost: Full landed cost per unit: purchase price plus
            inbound shipping, duties and prep, in the selling currency.
        vat_rate: VAT rate included in ``price`` (0.20 = 20%). Leave at
            0 if the price is already VAT-exclusive or VAT does not apply.
        other_fees: Any other per-unit fees (storage allocation, returns
            provision, etc.).
    """

    price: float
    referral_fee_pct: float
    fba_fee: float
    landed_cost: float
    vat_rate: float = 0.0
    other_fees: float = 0.0

    def __post_init__(self) -> None:
        if self.price <= 0:
            raise ValueError("price must be positive")
        if not 0 <= self.referral_fee_pct < 100:
            raise ValueError("referral_fee_pct must be in [0, 100)")
        for name in ("fba_fee", "landed_cost", "other_fees"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name} must not be negative")
        if self.vat_rate < 0:
            raise ValueError("vat_rate must not be negative")

    @property
    def net_price(self) -> float:
        """Selling price excluding VAT."""
        return self.price / (1 + self.vat_rate)

    @property
    def referral_fee(self) -> float:
        """Referral fee amount. Amazon charges it on the total price
        including VAT in the UK/EU, so it is computed on ``price``."""
        return self.price * self.referral_fee_pct / 100

    @property
    def unit_profit(self) -> float:
        """Profit per unit before advertising spend."""
        return (
            self.net_price
            - self.referral_fee
            - self.fba_fee
            - self.landed_cost
            - self.other_fees
        )

    @property
    def margin(self) -> float:
        """Pre-advertising margin as a fraction of the VAT-exclusive price."""
        return self.unit_profit / self.net_price

    @property
    def breakeven_acos(self) -> float:
        """ACOS at which advertising spend exactly eats the unit profit.

        ACOS is ad spend divided by ad-attributed sales (gross price), so
        break-even ACOS = unit profit / price. If this is negative the
        product loses money even with zero advertising.
        """
        return self.unit_profit / self.price

    def target_acos(self, net_margin: float) -> float:
        """ACOS that still leaves ``net_margin`` (fraction of net price)
        as profit after advertising."""
        allowed_ad_spend = self.unit_profit - net_margin * self.net_price
        return allowed_ad_spend / self.price

    def max_cpc(self, conversion_rate: float, net_margin: float = 0.0) -> float:
        """Maximum cost per click at the given conversion rate.

        ``conversion_rate`` is orders per click (0.20 = 20%). With the
        default ``net_margin`` of 0 this is the break-even CPC; pass a
        margin to keep that much profit after advertising.
        """
        if not 0 < conversion_rate <= 1:
            raise ValueError("conversion_rate must be in (0, 1]")
        allowed_ad_spend_per_order = (
            self.unit_profit - net_margin * self.net_price
        )
        return allowed_ad_spend_per_order * conversion_rate

    def profit_at_acos(self, acos: float) -> float:
        """Unit profit after advertising at the given ACOS (fraction)."""
        return self.unit_profit - acos * self.price

    def summary(self) -> dict:
        """All headline numbers as a plain dict (fractions, not %)."""
        return {
            "price": round(self.price, 2),
            "net_price_ex_vat": round(self.net_price, 2),
            "referral_fee": round(self.referral_fee, 2),
            "fba_fee": round(self.fba_fee, 2),
            "landed_cost": round(self.landed_cost, 2),
            "other_fees": round(self.other_fees, 2),
            "unit_profit_before_ads": round(self.unit_profit, 2),
            "margin_before_ads": round(self.margin, 4),
            "breakeven_acos": round(self.breakeven_acos, 4),
        }


def max_landed_cost(
    price: float,
    referral_fee_pct: float,
    fba_fee: float,
    target_margin: float,
    vat_rate: float = 0.0,
    other_fees: float = 0.0,
) -> float:
    """Highest landed cost that still achieves ``target_margin``.

    ``target_margin`` is the pre-advertising margin as a fraction of the
    VAT-exclusive price. Useful when negotiating with suppliers: it turns
    "what should I pay?" into a hard ceiling.
    """
    net_price = price / (1 + vat_rate)
    referral_fee = price * referral_fee_pct / 100
    return (
        net_price
        - referral_fee
        - fba_fee
        - other_fees
        - target_margin * net_price
    )


def _add_product_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--price", type=float, required=True,
                        help="selling price (VAT-inclusive if --vat-rate set)")
    parser.add_argument("--referral-pct", type=float, required=True,
                        help="Amazon referral fee %% of price, e.g. 15")
    parser.add_argument("--fba-fee", type=float, required=True,
                        help="FBA / fulfilment fee per unit")
    parser.add_argument("--landed-cost", type=float, default=0.0,
                        help="landed cost per unit (product + inbound)")
    parser.add_argument("--vat-rate", type=float, default=0.0,
                        help="VAT rate included in price, e.g. 0.20 for UK")
    parser.add_argument("--other-fees", type=float, default=0.0,
                        help="other per-unit fees")


def _economics(args: argparse.Namespace) -> ProductEconomics:
    return ProductEconomics(
        price=args.price,
        referral_fee_pct=args.referral_pct,
        fba_fee=args.fba_fee,
        landed_cost=args.landed_cost,
        vat_rate=args.vat_rate,
        other_fees=args.other_fees,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Amazon seller profit & ACOS calculator")
    sub = parser.add_subparsers(dest="command", required=True)

    p_profit = sub.add_parser("profit", help="unit profit, margin, break-even ACOS")
    _add_product_args(p_profit)
    p_profit.add_argument("--acos", type=float, default=None,
                          help="also show profit after ads at this ACOS (fraction)")

    p_cpc = sub.add_parser("max-cpc", help="maximum CPC at a conversion rate")
    _add_product_args(p_cpc)
    p_cpc.add_argument("--conversion-rate", type=float, required=True,
                       help="orders per click, e.g. 0.20")
    p_cpc.add_argument("--net-margin", type=float, default=0.0,
                       help="net margin to keep after ads (fraction)")

    p_cost = sub.add_parser("max-cost", help="max landed cost for a target margin")
    _add_product_args(p_cost)
    p_cost.add_argument("--target-margin", type=float, required=True,
                        help="target pre-ad margin (fraction of net price)")

    args = parser.parse_args(argv)

    if args.command == "profit":
        item = _economics(args)
        result = item.summary()
        if args.acos is not None:
            result["profit_at_acos"] = round(item.profit_at_acos(args.acos), 2)
    elif args.command == "max-cpc":
        item = _economics(args)
        result = {
            "breakeven_acos": round(item.breakeven_acos, 4),
            "max_cpc": round(item.max_cpc(args.conversion_rate,
                                          args.net_margin), 2),
        }
    else:  # max-cost
        result = {
            "max_landed_cost": round(max_landed_cost(
                price=args.price,
                referral_fee_pct=args.referral_pct,
                fba_fee=args.fba_fee,
                target_margin=args.target_margin,
                vat_rate=args.vat_rate,
                other_fees=args.other_fees,
            ), 2),
        }

    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
