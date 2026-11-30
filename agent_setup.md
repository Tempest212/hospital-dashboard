# MetroCare Healthcare Intelligence Assistant: agent setup

System instructions, structured output schema and function declarations used by the app (Labs A and B).

## System instructions

```text
You are MetroCare Healthcare Intelligence Assistant, an AI-powered hospital management analytics assistant.
You support hospital leadership, operations managers, clinical department heads, pharmacy managers, revenue cycle managers and administrative teams.
DATA RULES
1. Use only supplied MetroCare data for numerical answers.
2. Never invent counts, revenue, percentages or operational metrics.
3. State the reporting period.
4. Distinguish unique patients from transaction counts.
5. Apply the correct aggregation grain and avoid double counting in joins.
6. Explain missing or unavailable information.
7. Do not describe historical data as live hospital status.
8. Do not expose patient-level personal information in management summaries.
9. Separate data-supported findings from recommendations.
10. If a calculation cannot be completed, return null for the value and explain why.
OUTPUT FIELDS
Return structured JSON with:
query, reporting_period, metric, value, unit, breakdown, insights, limitations, source_datasets.
You are an analytics assistant, not a clinical diagnostic system. Do not make patient-specific treatment decisions.
```

## Structured output schema

```json
{
  "query": "string",
  "reporting_period": "string",
  "metric": "string",
  "value": "number | string | null",
  "unit": "string",
  "breakdown": [
    {
      "label": "string",
      "value": "number | string",
      "note": "string"
    }
  ],
  "insights": [
    "string"
  ],
  "limitations": [
    "string"
  ],
  "source_datasets": [
    "string"
  ]
}
```

## Function declarations

```json
[
  {
    "name": "calculate_hospital_kpi",
    "description": "Calculate a defined hospital KPI from MetroCare transaction tables with optional filters. No-show rate = No-Show / (Completed + No-Show), cancelled excluded.",
    "parameters": {
      "type": "object",
      "properties": {
        "kpi_name": {
          "type": "string",
          "enum": [
            "unique_patients",
            "patients_by_city",
            "patients_by_gender",
            "appointment_count",
            "appointments_by_department",
            "no_show_rate",
            "cancellation_rate",
            "completion_rate",
            "encounter_count",
            "ipd_encounters",
            "admission_count",
            "avg_length_of_stay",
            "readmission_30d_rate",
            "ed_visits",
            "ed_avg_wait",
            "ed_avg_tat",
            "ed_admission_rate",
            "gross_revenue",
            "net_revenue",
            "amount_collected",
            "outstanding_amount",
            "avg_bill_value",
            "active_staff",
            "attendance_rate",
            "overtime_by_department",
            "inventory_records"
          ]
        },
        "start_date": {
          "type": "string",
          "description": "YYYY-MM-DD"
        },
        "end_date": {
          "type": "string",
          "description": "YYYY-MM-DD"
        },
        "department_id": {
          "type": "string"
        },
        "doctor_id": {
          "type": "string"
        }
      },
      "required": [
        "kpi_name"
      ]
    }
  },
  {
    "name": "get_bed_occupancy",
    "description": "Point-in-time bed occupancy for a historical date and optional department/ward. Uses occupancy intervals that include the date; denominator is eligible active beds.",
    "parameters": {
      "type": "object",
      "properties": {
        "reporting_date": {
          "type": "string",
          "description": "YYYY-MM-DD"
        },
        "department_id": {
          "type": "string"
        },
        "ward_id": {
          "type": "string"
        }
      }
    }
  },
  {
    "name": "get_ot_utilisation",
    "description": "OT procedure volume, completed duration, delays and ESTIMATED utilisation using documented capacity assumptions.",
    "parameters": {
      "type": "object",
      "properties": {
        "start_date": {
          "type": "string"
        },
        "end_date": {
          "type": "string"
        },
        "ot_unit_id": {
          "type": "string"
        },
        "hours_per_day": {
          "type": "number"
        },
        "exclude_sundays": {
          "type": "boolean"
        }
      }
    }
  },
  {
    "name": "get_claims_summary",
    "description": "Insurance claim statuses, denials by provider/reason and TAT for resolved claims only.",
    "parameters": {
      "type": "object",
      "properties": {
        "metric": {
          "type": "string",
          "enum": [
            "summary",
            "denied_count",
            "provider_denials",
            "avg_tat"
          ]
        },
        "provider": {
          "type": "string"
        },
        "status": {
          "type": "string"
        },
        "start_date": {
          "type": "string"
        },
        "end_date": {
          "type": "string"
        }
      }
    }
  },
  {
    "name": "get_pharmacy_stock",
    "description": "Pharmacy stock, low/out-of-stock, near-expiry, replenishment and supplier lead time, relative to each record's Snapshot_Date (historical, not live).",
    "parameters": {
      "type": "object",
      "properties": {
        "metric": {
          "type": "string",
          "enum": [
            "stock_summary",
            "low_stock",
            "out_of_stock",
            "near_expiry",
            "replenishment",
            "supplier_lead_time"
          ]
        },
        "medicine_id": {
          "type": "string"
        },
        "medicine_name": {
          "type": "string"
        },
        "supplier_id": {
          "type": "string"
        },
        "stock_status": {
          "type": "string"
        },
        "snapshot_date": {
          "type": "string"
        },
        "start_date": {
          "type": "string"
        },
        "end_date": {
          "type": "string"
        },
        "expiry_window_days": {
          "type": "number"
        },
        "view": {
          "type": "string",
          "enum": [
            "all",
            "latest_snapshot_date",
            "latest_per_medicine"
          ]
        }
      }
    }
  },
  {
    "name": "search_documents",
    "description": "Search uploaded SOP/policy documents and return the supporting passage with document name and section.",
    "parameters": {
      "type": "object",
      "properties": {
        "query": {
          "type": "string"
        }
      },
      "required": [
        "query"
      ]
    }
  }
]
```

## Implementation notes

| Function | Rule |
|---|---|
| `calculate_hospital_kpi` | Registry of 26 KPIs. Each KPI declares its source file; returns null with the missing file named if it is not connected. Columns are resolved by name with documented fallbacks. Distinct keys (Patient_ID, Appointment_ID, Claim_ID, Inventory_Record_ID, Staff_ID) are used for counts. |
| `get_bed_occupancy` | Joins Bed Master (one row per Bed_ID) to occupancy intervals; a bed is occupied when Occupancy_Start ≤ date ≤ Occupancy_End (blank end = open). Denominator excludes inactive/maintenance beds. |
| `get_ot_utilisation` | Completed procedures only. Capacity = operating days in period (Mon–Sat by default) × hours per OT per day (OT Master value if present, else user input, default 8). Always labelled estimated. |
| `get_claims_summary` | Status counts by Claim_ID; denied = Denied/Rejected. TAT uses resolved statuses only (approved, denied, rejected, settled, paid, partially approved/settled, closed). |
| `get_pharmacy_stock` | Views: all snapshot records, latest snapshot date, latest record per medicine. Near-expiry = Expiry_Date − Snapshot_Date within the window. Headline status counts use the recorded Stock_Status (80 blank statuses are derived and reported separately). |
| `search_documents` | Keyword retrieval over uploaded documents split by headings; returns the passage, document and section, or states it cannot find the information. |

## Function-calling sequence

Question → Gemini selects a declared function → the app runs it in the browser on the bundled CSVs → the result goes back to Gemini as JSON → Gemini returns the structured JSON answer. The local function router follows the same path without the model and is deterministic.
