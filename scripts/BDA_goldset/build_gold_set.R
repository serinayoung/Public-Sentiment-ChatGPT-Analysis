# =============================================================
# KD44103 Big Data Analytics - Group 13
# Build the final gold set from the 4 members' labelled sheets
#   1. Check every sheet (rows, empty labels, skips)
#   2. Fleiss' Kappa on the shared tweets (G0001-G0200)
#   3. Final label for shared tweets by majority vote
#   4. Combine shared + own labels -> gold_set_final.csv
# Author: Yusrina binti Mohammad Yuseri (Member 4)
# AI-assisted (Claude), 2026-12-04
# =============================================================

library(dplyr)
library(readr)
library(tidyr)

# ---- 1. Settings ----------------------------------------------------
IN_FILES <- c(
  Esther       = "labelled/labelled_Esther.csv",
  Nurshurayani = "labelled/labelled_Nurshurayani.csv",
  Nurnisriza   = "labelled/labelled_Nurnisriza.csv",
  Yusrina      = "labelled/labelled_Yusrina.csv"
)
OUT_DIR <- "gold_set_output"
CLASSES <- c("negative", "neutral", "positive")

# Optional: resolve shared-tweet ties by hand. Create a CSV with columns
# gold_id,label and set its path here; leave as NA to drop tied tweets.
TIE_FILE <- NA

dir.create(OUT_DIR, showWarnings = FALSE)

# ---- 2. Load and check ------------------------------------------------
labels <- bind_rows(lapply(names(IN_FILES), function(m) {
  read_csv(IN_FILES[[m]], show_col_types = FALSE,
           col_types = cols(.default = col_character())) %>%
    mutate(member = m)
})) %>%
  mutate(label = tolower(trimws(coalesce(label, ""))),
         status = case_when(label %in% CLASSES ~ "labelled",
                            label == "skip"    ~ "skip",
                            label == ""        ~ "empty",
                            TRUE               ~ "invalid"))

check <- labels %>% count(member, part, status) %>%
  pivot_wider(names_from = status, values_from = n, values_fill = 0)
cat("\n=== Labelling check per member ===\n"); print(check)
write_csv(check, file.path(OUT_DIR, "labelling_check.csv"))

problems <- labels %>% filter(status %in% c("empty", "invalid"))
if (nrow(problems) > 0) {
  cat("\n[WARNING] Empty or invalid labels (excluded):\n")
  print(problems %>% select(member, gold_id, part, label))
  write_csv(problems %>% select(member, gold_id, part, label, text),
            file.path(OUT_DIR, "problems_empty_or_invalid.csv"))
}

# ---- 3. Fleiss' Kappa on shared tweets ----------------------------------
shared <- labels %>% filter(part == "shared")
n_raters <- n_distinct(shared$member)

shared_wide <- shared %>% select(gold_id, member, label) %>%
  pivot_wider(names_from = member, values_from = label)

# Kappa uses only tweets where ALL raters gave one of the 3 classes
kappa_items <- shared %>%
  group_by(gold_id) %>%
  filter(sum(label %in% CLASSES) == n_raters) %>%
  ungroup()

fleiss_kappa <- function(df) {
  counts <- df %>% count(gold_id, label) %>%
    complete(gold_id, label = CLASSES, fill = list(n = 0)) %>%
    pivot_wider(names_from = label, values_from = n) %>%
    select(all_of(CLASSES)) %>% as.matrix()
  N <- nrow(counts); n <- rowSums(counts)[1]
  P_i   <- (rowSums(counts^2) - n) / (n * (n - 1))
  P_bar <- mean(P_i)
  p_j   <- colSums(counts) / (N * n)
  P_e   <- sum(p_j^2)
  list(kappa = (P_bar - P_e) / (1 - P_e), N = N, n = n,
       observed = P_bar, expected = P_e)
}

fk <- fleiss_kappa(kappa_items)
interpret <- function(k) cut(k, c(-Inf, 0, .2, .4, .6, .8, 1),
  labels = c("Poor", "Slight", "Fair", "Moderate", "Substantial", "Almost perfect"))

full_agree <- kappa_items %>% group_by(gold_id) %>%
  summarise(all_same = n_distinct(label) == 1) %>% pull(all_same) %>% mean()

kappa_tbl <- tibble(
  shared_tweets           = n_distinct(shared$gold_id),
  used_for_kappa          = fk$N,
  excluded_skip_or_empty  = n_distinct(shared$gold_id) - fk$N,
  raters                  = fk$n,
  fleiss_kappa            = round(fk$kappa, 3),
  interpretation          = as.character(interpret(fk$kappa)),
  observed_agreement      = round(fk$observed, 3),
  expected_agreement      = round(fk$expected, 3),
  all_raters_identical    = round(full_agree, 3)
)
cat("\n=== Fleiss' Kappa (shared tweets) ===\n"); print(t(kappa_tbl))
write_csv(kappa_tbl, file.path(OUT_DIR, "kappa_summary.csv"))

# ---- 4. Majority vote for shared tweets ---------------------------------
votes <- shared %>% filter(label %in% CLASSES) %>%
  count(gold_id, label, name = "votes") %>%
  group_by(gold_id) %>%
  mutate(valid_votes = sum(votes)) %>%
  arrange(gold_id, desc(votes)) %>%
  summarise(valid_votes = first(valid_votes),
            top_label   = first(label),
            top_votes   = first(votes),
            tie         = sum(votes == max(votes)) > 1,
            .groups = "drop")

shared_final <- shared %>% distinct(gold_id, text) %>%
  left_join(votes, by = "gold_id") %>%
  mutate(valid_votes = coalesce(valid_votes, 0L),
         decision = case_when(valid_votes < 2 ~ "dropped: fewer than 2 valid labels",
                              tie            ~ "dropped: tie",
                              TRUE           ~ "majority"))

if (!is.na(TIE_FILE) && file.exists(TIE_FILE)) {
  fixes <- read_csv(TIE_FILE, show_col_types = FALSE) %>%
    mutate(label = tolower(trimws(label))) %>% filter(label %in% CLASSES)
  shared_final <- shared_final %>% left_join(fixes, by = "gold_id") %>%
    mutate(top_label = ifelse(!is.na(label), label, top_label),
           decision  = ifelse(!is.na(label), "tie resolved by group", decision)) %>%
    select(-label)
}

ties <- shared_final %>% filter(decision == "dropped: tie")
if (nrow(ties) > 0) {
  write_csv(shared_wide %>% filter(gold_id %in% ties$gold_id) %>%
              left_join(shared_final %>% select(gold_id, text), by = "gold_id"),
            file.path(OUT_DIR, "shared_ties_to_resolve.csv"))
}

cat("\n=== Shared tweets: final decision ===\n"); print(count(shared_final, decision))

# ---- 5. Combine shared + own -> final gold set ------------------------------
gold_shared <- shared_final %>%
  filter(decision %in% c("majority", "tie resolved by group")) %>%
  transmute(gold_id, text, label = top_label, source = "shared (majority vote)")

gold_own <- labels %>%
  filter(part == "own", label %in% CLASSES) %>%
  transmute(gold_id, text, label, source = paste0("own (", member, ")"))

gold_final <- bind_rows(gold_shared, gold_own) %>% arrange(gold_id)
stopifnot(!any(duplicated(gold_final$gold_id)))

write_csv(gold_final, file.path(OUT_DIR, "gold_set_final.csv"))
write_csv(shared_wide, file.path(OUT_DIR, "shared_labels_all_raters.csv"))

cat("\n=== Final gold set ===\n")
cat("Total tweets:", nrow(gold_final), "\n")
print(count(gold_final, label) %>% mutate(pct = round(100 * n / sum(n), 1)))
print(count(gold_final, source))
cat("\nDone. Files saved in:", normalizePath(OUT_DIR), "\n")
