// Generated from product/validation/extension/results.json by views.py.
export default {
  "title": "Does the sales floor help when zero stock is recorded?",
  "answer": "Across 40 stores, the fractional sales floor covered 14 more recorded units at the fixed budget and 14 fewer when orders were capped at observed need. The rounded rule gained two at the fixed budget and tied under the cap.",
  "metric": "Extra units of recorded sales covered vs. sales alone",
  "unit": "",
  "digits": 0,
  "method": "Track 2,280 intermittent store–item pairs. At each review, compare observed sales with a historical floor applied only at recorded zero stock. Ration identical quantities by need. Check coverage of the next 14 days of gross sales above starting inventory.",
  "boundary": "Recorded sales can miss unmet demand. These independent order simulations start from observed inventory. They do not estimate actual sales recovered by a policy.",
  "source": "Smith (2026) · Retail Transactions and Stocks Data · CC BY 4.0",
  "sourceUrl": "https://data.mendeley.com/datasets/27x8mjm8k4/1",
  "key": "retail",
  "tag": "40 stores",
  "teaser": "A fractional floor gained 14 units at fixed volume and lost 14 under a cap.",
  "action": "Check inventory",
  "filter": "Measure",
  "code": "https://github.com/limingrui679-design/retail-replenishment-lab/tree/main/product/validation/extension",
  "views": [
    {
      "name": "Net coverage",
      "note": "Zero means the rule tied recent sales. The 95% intervals resample adjacent review periods. With 11 reviews, small differences are uncertain.",
      "rows": [
        [
          "Rounded · 75%",
          2,
          "5,033 units ordered per rule across 11 reviews. 598 shifted.",
          [
            -1.0,
            5.0
          ]
        ],
        [
          "Fractional · 75%",
          14,
          "5,033 units ordered per rule across 11 reviews. 1,803 shifted.",
          [
            5.0,
            26.0
          ]
        ],
        [
          "Rounded · 100%",
          2,
          "6,717 units ordered per rule across 11 reviews. 781 shifted.",
          [
            -2.0,
            5.0
          ]
        ],
        [
          "Fractional · 100%",
          14,
          "6,717 units ordered per rule across 11 reviews. 2,400 shifted.",
          [
            3.0,
            28.0
          ]
        ],
        [
          "Rounded · 125%",
          2,
          "8,393 units ordered per rule across 11 reviews. 995 shifted.",
          [
            -1.0,
            5.0
          ]
        ],
        [
          "Fractional · 125%",
          18,
          "8,393 units ordered per rule across 11 reviews. 3,011 shifted.",
          [
            6.0,
            33.0
          ]
        ],
        [
          "Rounded · cap",
          0,
          "2,559 units per rule. Capped at unadjusted need.",
          [
            -4.0,
            4.0
          ]
        ],
        [
          "Fractional · cap",
          -14,
          "2,559 units per rule. Capped at unadjusted need.",
          [
            -28.0,
            -1.0
          ]
        ]
      ],
      "metric": "Extra units of recorded sales covered vs. sales alone",
      "unit": "",
      "digits": 0
    },
    {
      "name": "75% budget",
      "note": "All three rules ordered 5,033 units. Only 175 units of recorded sales exceeded opening stock across the eligible windows. The order cap stops at sales-only need.",
      "rows": [
        [
          "Sales alone",
          115,
          "65.7% of the recorded shortfall covered"
        ],
        [
          "Rounded floor",
          117,
          "66.9% of the recorded shortfall covered"
        ],
        [
          "Fractional floor",
          129,
          "73.7% of the recorded shortfall covered"
        ]
      ],
      "metric": "Units covered above starting stock",
      "unit": "",
      "digits": 0
    },
    {
      "name": "Base budget",
      "note": "All three rules ordered 6,717 units. Only 175 units of recorded sales exceeded opening stock across the eligible windows. The order cap stops at sales-only need.",
      "rows": [
        [
          "Sales alone",
          116,
          "66.3% of the recorded shortfall covered"
        ],
        [
          "Rounded floor",
          118,
          "67.4% of the recorded shortfall covered"
        ],
        [
          "Fractional floor",
          130,
          "74.3% of the recorded shortfall covered"
        ]
      ],
      "metric": "Units covered above starting stock",
      "unit": "",
      "digits": 0
    },
    {
      "name": "125% budget",
      "note": "All three rules ordered 8,393 units. Only 175 units of recorded sales exceeded opening stock across the eligible windows. The order cap stops at sales-only need.",
      "rows": [
        [
          "Sales alone",
          117,
          "66.9% of the recorded shortfall covered"
        ],
        [
          "Rounded floor",
          119,
          "68.0% of the recorded shortfall covered"
        ],
        [
          "Fractional floor",
          135,
          "77.1% of the recorded shortfall covered"
        ]
      ],
      "metric": "Units covered above starting stock",
      "unit": "",
      "digits": 0
    },
    {
      "name": "Order cap",
      "note": "All three rules ordered 2,559 units. Only 175 units of recorded sales exceeded opening stock across the eligible windows. The order cap stops at sales-only need.",
      "rows": [
        [
          "Sales alone",
          111,
          "63.4% of the recorded shortfall covered"
        ],
        [
          "Rounded floor",
          111,
          "63.4% of the recorded shortfall covered"
        ],
        [
          "Fractional floor",
          97,
          "55.4% of the recorded shortfall covered"
        ]
      ],
      "metric": "Units covered above starting stock",
      "unit": "",
      "digits": 0
    }
  ]
};
