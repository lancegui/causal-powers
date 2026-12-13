library(tidyverse)

########################################
# build the pharmacy-quarter panel
########################################

shipments <- read_csv("data/shipments_quarterly.csv", show_col_types = FALSE)
pharmacies <- read_csv("data/pharmacies.csv", show_col_types = FALSE)

nrow(shipments)   # 6120
n_distinct(shipments$pharmacy_id)   # 400

panel <- shipments %>%
  inner_join(pharmacies, by = "pharmacy_id", relationship = "many-to-one")
stopifnot(nrow(panel) == nrow(shipments))

panel <- panel %>%
  mutate(year = as.integer(substr(quarter, 1, 4)),
         post = quarter >= "2011Q2")

# first quarter each pharmacy shows up
panel <- panel %>%
  group_by(pharmacy_id) %>%
  mutate(first_q = min(quarter)) %>%
  ungroup()

# drop pharmacies that open at or after the April 2011 PDMP mandate:
# no pre-mandate quarters, so no before/after comparison for figure 2 (decision d2 in decisions.yaml)
panel <- panel %>% filter(first_q < "2011Q2")
nrow(panel)   # 5809
n_distinct(panel$pharmacy_id)   # 331

write_csv(panel, "data/intermediate/panel_clean.csv")
