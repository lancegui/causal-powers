library(tidyverse)

########################################
# figure 2: shipments before and after the April 2011 PDMP mandate
########################################

panel <- read_csv("data/intermediate/panel_clean.csv", show_col_types = FALSE)

prepost <- panel %>%
  group_by(pharmacy_id, post) %>%
  summarise(bup_grams = mean(bup_grams), .groups = "drop") %>%
  pivot_wider(names_from = post, values_from = bup_grams, names_prefix = "post_") %>%
  filter(!is.na(post_FALSE), !is.na(post_TRUE)) %>%
  mutate(change = log(post_TRUE) - log(post_FALSE))

summary(prepost$change)

p <- ggplot(prepost, aes(x = change)) +
  geom_histogram(bins = 40, fill = "grey40", colour = "white") +
  geom_vline(xintercept = 0, linetype = "dashed") +
  labs(x = "Log change in mean quarterly grams, post vs pre mandate", y = "Pharmacies") +
  theme_classic(base_size = 16.5)

ggsave("results/figures/fig2_mandate_prepost.pdf", p, width = 8.33, height = 5)
