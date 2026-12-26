"""Archive the FX input used by the December 2026 V4 endpoint audit."""

from unittest.mock import patch

from antive.ai import currency_fx


V4_FX_REFERENCE = {
    "AS_OF": "2026-12-18",
    "SOURCE_URL": "https://www.ecb.europa.eu/stats/exchange/eurofxref/shared/pdf/2026/12/20261218.pdf",
    "SOURCE_SHA256": "bf6c0b6907250d33bc4776b4211d3204214acda4b11bd08e369aeaf9f2e07095",
    "PER_EUR": {"EUR": "1", "IDR": "19717.36", "USD": "1.0704", "GBP": "0.83648", "JPY": "172.87", "CNY": "7.1757"},
}


def frozen_v4_fx(day):
    return patch.multiple(currency_fx, reference_day=lambda: day, **V4_FX_REFERENCE)
