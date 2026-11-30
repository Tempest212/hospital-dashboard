"""
Independent expected results for the MetroCare 30-question test log (Lab F).

Run:  python expected_results.py public/data
      (the folder that holds the 18 MetroCare CSV files)

Every figure is calculated with pandas straight from the CSVs, independently of the web app.
Rounding: averages and percentages are rounded to 2 decimals; tolerance for comparison = 0.01.
Counts must match exactly.
"""
import sys
import pandas as pd

D = sys.argv[1] if len(sys.argv) > 1 else "public/data"
read = lambda name, **kw: pd.read_csv(f"{D}/MetroCare_{name}.csv", **kw)

pat = read("Patient_Master")
dept = read("Department_Master").set_index("Department_ID").Department_Name
apt = read("Appointment_Transactions")
enc = read("Encounter_Master")
adm = read("Admission_Transactions", parse_dates=["Admission_Date", "Discharge_Date"])
bm = read("Bed_Master")
occ = read("Bed_Occupancy", parse_dates=["Occupancy_Start", "Occupancy_End"])
ed = read("ED_Transactions")
otm = read("OT_Master")
ot = read("OT_Transactions", parse_dates=["Actual_Start"])
bill = read("Billing_Transactions")
clm = read("Insurance_Claims")
inv = read("Pharmacy_Inventory", parse_dates=["Snapshot_Date", "Expiry_Date"])
sup = read("Supplier_Master")
staff = read("Staff_Master")
ros = read("Staff_Roster")

R = {}
r2 = lambda x: round(float(x), 2)

# Patients
R["Q01"] = pat.Patient_ID.nunique()
city = pat.fillna({"City": "(blank)"}).groupby("City").Patient_ID.nunique().sort_values(ascending=False)
R["Q02"] = "; ".join(f"{k}: {v}" for k, v in city.head(6).items())
gender = pat.groupby("Gender").Patient_ID.nunique().sort_values(ascending=False)
R["Q03"] = "; ".join(f"{k}: {v}" for k, v in gender.items())

# Appointments
by_dept = apt.groupby("Department_ID").Appointment_ID.nunique().sort_values(ascending=False)
R["Q04"] = dept[by_dept.index[0]]
s = apt.Appointment_Status.value_counts()
R["Q05"] = r2(s["No-Show"] / (s["Completed"] + s["No-Show"]) * 100)   # cancelled excluded

# Clinical
R["Q06"] = enc.Encounter_ID.nunique()
R["Q07"] = enc[enc.Encounter_Type == "IPD"].Encounter_ID.nunique()
R["Q08"] = r2(adm.Length_of_Stay_Days.mean())
# Q09: index = discharges with a complete 30-day window (Readmission_Window_Complete = Yes,
# i.e. discharged on or before 2025-12-01). Readmitted = same patient has another admission
# 1-30 days after the index discharge.
idx = adm[adm.Readmission_Window_Complete == "Yes"]
def readmitted(r):
    o = adm[(adm.Patient_ID == r.Patient_ID) & (adm.Admission_ID != r.Admission_ID)]
    d = (o.Admission_Date - r.Discharge_Date).dt.days
    return ((d > 0) & (d <= 30)).any()
re = idx.apply(readmitted, axis=1).sum()
R["Q09"] = r2(re / len(idx) * 100)
Q09_NOTE = (f"{re} of {len(idx)} index discharges readmitted within 30 days. "
            f"Note: the recorded Readmitted_Within_30_Days flag is 1 for {int(adm.Readmitted_Within_30_Days.sum())} rows.")

# Beds: point-in-time occupancy on 2025-06-30 from intervals (date level, start <= D <= end)
D0 = pd.Timestamp("2025-06-30")
active = bm[bm.Bed_Status == "Active"]
o = occ[(occ.Occupancy_Start.dt.normalize() <= D0) &
        (occ.Occupancy_End.isna() | (occ.Occupancy_End.dt.normalize() >= D0)) &
        occ.Bed_ID.isin(active.Bed_ID)]
occupied = o.Bed_ID.nunique()
R["Q10"] = r2(occupied / len(active) * 100)
ward = active.assign(occ=active.Bed_ID.isin(o.Bed_ID)).groupby("Ward_Name").occ.mean().sort_values(ascending=False)
R["Q11"] = ward.index[0]
Q10_NOTE = f"{occupied} occupied / {len(active)} active beds on 2025-06-30"

# Emergency
R["Q12"] = ed.ED_Visit_ID.nunique()
R["Q13"] = r2(ed.ED_Wait_Time_Minutes.mean())
R["Q14"] = r2((ed.Disposition == "Admitted").mean() * 100)

# OT (completed procedures only)
done = ot[ot.Procedure_Status == "Completed"]
R["Q15"] = done.OT_Unit_ID.value_counts().index[0]
R["Q16"] = r2(done.Actual_Duration_Minutes.mean())
# Q17: capacity = Mon-Sat days between first and last Actual_Start x Daily_Capacity_Hours (OT Master)
days = pd.date_range(done.Actual_Start.min().normalize(), done.Actual_Start.max().normalize())
op_days = int((days.dayofweek != 6).sum())
hours = otm.set_index("OT_Unit_ID").Daily_Capacity_Hours
util = (done.groupby("OT_Unit_ID").Actual_Duration_Minutes.sum() / (op_days * hours * 60) * 100).sort_values(ascending=False)
R["Q17"] = util.index[0]
Q17_NOTE = f"{util.index[0]} {util.iloc[0]:.2f}% estimated; {op_days} Mon-Sat operating days x {int(hours.iloc[0])} h/day (OT Master)"

# Finance
R["Q18"] = r2(bill.Gross_Amount.sum())
R["Q19"] = r2(bill.Net_Amount.sum())
R["Q20"] = r2(bill.Outstanding_Amount.sum())
R["Q21"] = r2(bill.Gross_Amount.sum() / bill.Bill_ID.nunique())

# Insurance
R["Q22"] = clm[clm.Claim_Status == "Denied"].Claim_ID.nunique()
R["Q23"] = clm[clm.Claim_Status == "Denied"].Insurance_Provider.value_counts().index[0]
resolved = clm[clm.Claim_Status.isin(["Approved", "Partially Approved", "Denied"])]
R["Q24"] = r2(resolved.Claim_TAT_Days.mean())

# Pharmacy
R["Q25"] = int((inv.Stock_Status == "Low Stock").sum())
dd = (inv.Expiry_Date - inv.Snapshot_Date).dt.days
R["Q26"] = int(((dd >= 0) & (dd <= 90)).sum())
R["Q27"] = sup.sort_values("Average_Lead_Time_Days", ascending=False).Supplier_ID.iloc[0]

# Workforce
R["Q28"] = staff[staff.Employment_Status == "Active"].Staff_ID.nunique()
R["Q29"] = r2((ros.Attendance_Status == "Present").mean() * 100)
R["Q30"] = dept[ros.groupby("Department_ID").Overtime_Hours.sum().idxmax()]

NOTES = {"Q09": Q09_NOTE, "Q10": Q10_NOTE, "Q17": Q17_NOTE,
         "Q25": f"records; {inv[inv.Stock_Status == 'Low Stock'].Medicine_ID.nunique()} medicines",
         "Q26": f"records within 90 days of expiry at snapshot; {inv[(dd >= 0) & (dd <= 90)].Medicine_ID.nunique()} medicines",
         "Q24": "Resolved claims only (Approved, Partially Approved, Denied); Pending excluded"}

if __name__ == "__main__":
    for k, v in R.items():
        print(k, v, "|", NOTES.get(k, ""))
