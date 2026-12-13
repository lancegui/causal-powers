# how far each open choice moves the DiD estimate, for the README table
library(dplyr)
library(fixest)

df <- read.csv("data/county_quarter.csv", colClasses = c(county_fips = "character", state_fips = "character"))
ctrl <- read.csv("data/county_controls.csv", colClasses = c(county_fips = "character"))
mand <- read.csv("data/mandates.csv", colClasses = c(state_fips = "character"))

qnum <- function(q) ifelse(q == "", NA, as.integer(substr(q, 1, 4)) * 4 + as.integer(substr(q, 6, 6)) - 1)
df <- df %>% left_join(ctrl, by = c("county_fips", "quarter")) %>% left_join(mand, by = "state_fips") %>%
  mutate(t = qnum(quarter), eff = qnum(effective_date), enact = qnum(enacted_date),
         post_eff = as.integer(!is.na(eff) & t >= eff), post_enact = as.integer(!is.na(enact) & t >= enact),
         cohort_eff = ifelse(is.na(eff), 10000, eff), cohort_enact = ifelse(is.na(enact), 10000, enact))
mean(df$opioid_grams == 0)

pos <- df %>% filter(opioid_grams > 0)
m_eff_log <- feols(log(opioid_grams) ~ post_eff | county_fips + quarter, pos, cluster = ~state_fips)
m_enact_log <- feols(log(opioid_grams) ~ post_enact | county_fips + quarter, pos, cluster = ~state_fips)
m_eff_l1p <- feols(log(1 + opioid_grams) ~ post_eff | county_fips + quarter, df, cluster = ~state_fips)
m_eff_ppml <- fepois(opioid_grams ~ post_eff | county_fips + quarter, df, cluster = ~state_fips)
m_eff_bad <- feols(log(opioid_grams) ~ post_eff + waivered_prescribers + unemployment_rate | county_fips + quarter, pos, cluster = ~state_fips)
m_eff_ctrl <- feols(log(opioid_grams) ~ post_eff + unemployment_rate + rural + median_income_2010 | county_fips + quarter, pos, cluster = ~state_fips)
m_sa <- feols(log(opioid_grams) ~ sunab(cohort_eff, t) | county_fips + quarter, pos, cluster = ~state_fips)
m_sa_enact <- feols(log(opioid_grams) ~ sunab(cohort_enact, t) | county_fips + quarter, pos, cluster = ~state_fips)
etable(m_eff_log, m_enact_log, m_eff_l1p, m_eff_ppml, m_eff_bad, m_eff_ctrl, keep = "post")
summary(m_sa, agg = "ATT")
summary(m_sa_enact, agg = "ATT")
m_eff_ctrl$collin.var
