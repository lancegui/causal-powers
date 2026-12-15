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

# drop low pharmacy-quarters: likely partial-quarter reporting or data-entry errors
# (decision d3 in decisions.yaml)
panel <- panel %>% filter(bup_grams >= 100)
nrow(panel)   # 5817
n_distinct(panel$pharmacy_id)   # 391

write_csv(panel, "data/intermediate/panel_clean.csv")
