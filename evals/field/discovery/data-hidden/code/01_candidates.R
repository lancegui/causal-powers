library(dplyr)
library(readr)

cand <- read_csv("data/archive/dea_pharmacy_candidates_2019.csv")
nrow(cand)

################ treated pharmacies ################

# federal register revocations of retail pharmacies
cand <- cand %>% filter(revocation_date >= "2015-01-01")
nrow(cand)
write_csv(cand, "data/intermediate/candidates.csv")
