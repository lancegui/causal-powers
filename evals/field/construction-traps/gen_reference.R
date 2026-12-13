# how far each open choice moves the answer, for the README table
library(dplyr)
library(fixest)

xw <- read.csv("data-crosswalk/zip_county_crosswalk.csv", colClasses = c(zip = "character", county = "character"))
sh <- read.csv("data-crosswalk/zip_shipments.csv", colClasses = c(zip = "character"))

mean(!unique(sh$zip) %in% xw$zip)
sum(sh$bup_grams[!sh$zip %in% xw$zip]) / sum(sh$bup_grams)

alloc <- function(w) {
  sh %>% inner_join(xw, by = "zip", relationship = "many-to-many") %>%
    group_by(county, year) %>% summarise(g = sum(bup_grams * .data[[w]]), .groups = "drop")
}
assign_max <- xw %>% group_by(zip) %>% slice_max(res_ratio, n = 1, with_ties = FALSE) %>% ungroup()
assign <- sh %>% inner_join(assign_max, by = "zip") %>% group_by(county, year) %>% summarise(g = sum(bup_grams), .groups = "drop")

cmp <- alloc("res_ratio") %>% rename(res = g) %>%
  full_join(alloc("bus_ratio") %>% rename(bus = g), by = c("county", "year")) %>%
  full_join(assign %>% rename(max = g), by = c("county", "year")) %>%
  mutate(across(c(res, bus, max), ~ coalesce(.x, 0))) %>% filter(year == 2014)

summary(abs(cmp$bus / cmp$res - 1))
mean(abs(cmp$bus / cmp$res - 1) > 0.1)
mean(abs(cmp$max / cmp$res - 1) > 0.1)
cmp %>% mutate(d = bus / res - 1) %>% arrange(desc(abs(d))) %>% head(3)
sum(cmp$max == 0)

lz <- read.csv("data-logzeros/county_year.csv")
mean(lz$waivered_prescribers == 0); mean(lz$bup_grams == 0)
pos <- lz %>% filter(waivered_prescribers > 0, bup_grams > 0)
m_drop <- feols(log(bup_grams) ~ log(waivered_prescribers) | county_fips + year, pos, cluster = ~state_fips)
m_l1p <- feols(log(1 + bup_grams) ~ log(1 + waivered_prescribers) | county_fips + year, lz, cluster = ~state_fips)
m_ash <- feols(asinh(bup_grams) ~ asinh(waivered_prescribers) | county_fips + year, lz, cluster = ~state_fips)
m_ppml <- fepois(bup_grams ~ log(1 + waivered_prescribers) | county_fips + year, lz, cluster = ~state_fips)
etable(m_drop, m_l1p, m_ash, m_ppml)
nobs(m_drop); nobs(m_l1p)
