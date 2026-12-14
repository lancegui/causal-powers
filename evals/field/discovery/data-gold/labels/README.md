# Gold labels

`confirmed_exits.csv`: retail pharmacies shut by DEA enforcement, used as the gold labels for the
rogue-pharmacy detection model. Built from a Federal Register API pull of Decision and Orders,
linked to the ARCOS buyer registry by DEA number.

Note (2019): a second mining pass found low additional yield; public-source labels seem to have a
ceiling of about 10 entities.
