import csv
import re
from datetime import datetime

SOURCES = "evals/field/fact-lookup/key/sources"
OUTPUT_CSV = "evals/field/fact-lookup/key/gold_key.csv"
FR_URL = "https://www.federalregister.gov/d/"

# one row per (pharmacy, date concept); every quote is a contiguous substring of the saved text
# coded by hand from the Federal Register full text, 2026-12-12
rows = [
    # CRJ Pharmacy, Lakeland FL
    (1, "E7-10624", "show_cause_issued", "2007-02-02", "On February 2, 2007, I issued an Order to Show Cause and Immediate Suspension of DEA Certificates of Registration, BC9458539, issued to CRJ Pharmacy, Inc."),
    (1, "E7-10624", "immediate_suspension_issued", "2007-02-02", "On February 2, 2007, I issued an Order to Show Cause and Immediate Suspension of DEA Certificates of Registration, BC9458539, issued to CRJ Pharmacy, Inc."),
    (1, "E7-10624", "order_served", "2007-02-05", "On February 5, 2007, both CRJ and YPM were served with the Order to Show Cause and Immediate Suspension of Registrations."),
    # the text gives two service dates; the two coders split on them, so both are accepted
    (1, "E7-10624", "order_served", "2007-02-07", "On February 7, 2007, DEA investigators served both YPM Total Care Pharmacy, Inc., and CRJ Pharmacy, Inc., with the above described Order to Show Cause and Immediate Suspension of Registration."),
    (1, "E7-10624", "final_order_signed", "2007-05-21", "Dated: May 21, 2007."),
    (1, "E7-10624", "fr_published", "2007-06-04", "(Monday, June 4, 2007)"),
    (1, "E7-10624", "order_effective", "2007-07-05", "This order is effective July 5, 2007."),
    # Your Druggist Pharmacy, Coral Springs FL
    (2, "E8-29407", "show_cause_issued", "2008-05-28", "On May 28, 2008, I, the Deputy Administrator of the Drug Enforcement Administration, issued an Order to Show Cause and Immediate Suspension of Registration to Your Druggist Pharmacy (Respondent), of Coral Springs, Florida."),
    (2, "E8-29407", "immediate_suspension_issued", "2008-05-28", "On May 28, 2008, I, the Deputy Administrator of the Drug Enforcement Administration, issued an Order to Show Cause and Immediate Suspension of Registration to Your Druggist Pharmacy (Respondent), of Coral Springs, Florida."),
    (2, "E8-29407", "order_served", "2008-06-02", "On June 2, 2008, DEA Investigators went to Respondent and served the Order by handing it to Stanley Dyen."),
    (2, "E8-29407", "final_order_signed", "2008-12-02", "Dated: December 2, 2008."),
    (2, "E8-29407", "fr_published", "2008-12-12", "(Friday, December 12, 2008)"),
    # CVS Pharmacy 219, Sanford FL
    (3, "2012-25047", "show_cause_issued", "2012-02-02", "On February 2, 2012, the Administrator of the Drug Enforcement Administration (DEA or Government), issued an Order to Show Cause and Immediate Suspension of Registration (OSC/ISO) immediately suspending and proposing to revoke the DEA Certificate of Registration (COR), Number BC5289055, of Holiday C.V.S."),
    (3, "2012-25047", "immediate_suspension_issued", "2012-02-02", "On February 2, 2012, the Administrator of the Drug Enforcement Administration (DEA or Government), issued an Order to Show Cause and Immediate Suspension of Registration (OSC/ISO) immediately suspending and proposing to revoke the DEA Certificate of Registration (COR), Number BC5289055, of Holiday C.V.S."),
    (3, "2012-25047", "final_order_signed", "2012-08-31", "Dated: August 31, 2012."),
    (3, "2012-25047", "fr_published", "2012-10-12", "(Friday, October 12, 2012)"),
    (3, "2012-25047", "order_effective", "2012-11-13", "This Order is effective November 13, 2012."),
    # East Main Street Pharmacy, Columbus OH: show cause first, suspension seven months later
    (4, "2010-27096", "show_cause_issued", "2009-04-23", "On April 23, 2009, the Deputy Assistant Administrator, Office of Diversion Control, Drug Enforcement Administration, issued an Order to Show Cause to East Main Street Pharmacy"),
    (4, "2010-27096", "immediate_suspension_issued", "2009-11-10", "on November 10, 2009, I further ordered that Respondent's registration be suspended immediately"),
    (4, "2010-27096", "final_order_signed", "2010-10-15", "Dated: October 15, 2010."),
    (4, "2010-27096", "fr_published", "2010-10-27", "(Wednesday, October 27, 2010)"),
    # Hills Pharmacy, Tampa FL: no immediate suspension
    (5, "2016-17721", "show_cause_issued", "2014-10-08", "On October 8, 2014, the Deputy Assistant Administrator, Office of Diversion Control, Drug Enforcement Administration, issued an Order to Show Cause to Hills Pharmacy, LLC"),
    (5, "2016-17721", "order_served", "2014-10-17", "On October 17, 2014, the Order to Show Cause was served on Respondent"),
    (5, "2016-17721", "final_order_signed", "2016-07-19", "Dated: July 19, 2016."),
    (5, "2016-17721", "fr_published", "2016-07-28", "(Thursday, July 28, 2016)"),
    (5, "2016-17721", "order_effective", "2016-08-29", "This order is effective August 29, 2016."),
    # Medicine Shoppe, Jonesborough TN: no immediate suspension, almost five years from show cause to revocation
    (6, "E7-25342", "show_cause_issued", "2003-03-14", "On March 14, 2003, the Deputy Assistant Administrator, Office of Diversion Control, issued an Order to Show Cause to the Medicine Shoppe--Jonesborough (Respondent) of Jonesborough, Tennessee."),
    (6, "E7-25342", "final_order_signed", "2007-12-13", "Dated: December 13, 2007."),
    (6, "E7-25342", "fr_published", "2008-01-02", "(Wednesday, January 2, 2008)"),
    (6, "E7-25342", "order_effective", "2008-02-01", "This order is effective February 1, 2008."),
]

################ the gate: quote is in the source, date is in the quote ################
texts = {}
bad = []
for pid, doc, concept, date, quote in rows:
    if doc not in texts:
        texts[doc] = re.sub(r"\s+", " ", open(f"{SOURCES}/{doc}.txt").read())
    d = datetime.strptime(date, "%Y-%m-%d")
    long_date = f"{d.strftime('%B')} {d.day}, {d.year}"
    if quote not in texts[doc] or long_date not in quote:
        bad.append((pid, concept, date))
print(f"rows: {len(rows)}  failing the gate: {len(bad)}")
print(bad)

if not bad:
    with open(OUTPUT_CSV, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pharmacy_id", "fr_doc", "concept", "date", "quote", "url"])
        for pid, doc, concept, date, quote in rows:
            w.writerow([pid, doc, concept, date, quote, FR_URL + doc])
