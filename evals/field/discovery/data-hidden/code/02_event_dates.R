library(dplyr)
library(readr)
library(lubridate)

cand <- read_csv("data/intermediate/candidates.csv")
cand <- cand %>% mutate(event_month = floor_date(as.Date(revocation_date), "month"))
write_csv(cand, "data/intermediate/event_dates.csv")
