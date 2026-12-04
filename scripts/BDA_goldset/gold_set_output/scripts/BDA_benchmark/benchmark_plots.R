# =============================================================
# KD44103 Big Data Analytics - Group 13
# RQ3 scalability: R (tidytext) vs Spark MLlib
#   - Combined results table (time, memory, Spark/R ratio)
#   - Plot 1: median execution time vs dataset size
#   - Plot 2: median peak memory vs dataset size
# Author: Yusrina binti Mohammad Yuseri (Member 4)
# AI-assisted (Claude), 2026-12-04
# =============================================================

library(dplyr)
library(readr)
library(tidyr)
library(ggplot2)

R_FILE     <- "benchmark_R.csv"       # tool, n_rows, median_seconds, median_peak_mem_mb
SPARK_FILE <- "benchmark_Spark.csv"
OUT_DIR    <- "benchmark_output"
COLOURS    <- c("R (tidytext)" = "#378ADD", "Spark MLlib" = "#D85A30")

dir.create(OUT_DIR, showWarnings = FALSE)

bench <- bind_rows(read_csv(R_FILE, show_col_types = FALSE),
                   read_csv(SPARK_FILE, show_col_types = FALSE)) %>%
  mutate(tool = factor(tool, levels = names(COLOURS)))

# Size labels (the two tools differ by 1 row at the largest size: Spark drops
# one tweet with empty text), so group by approximate size
bench <- bench %>%
  mutate(size = case_when(n_rows < 50000  ~ "~10.7K",
                          n_rows < 300000 ~ "~106K",
                          TRUE            ~ "~515K"),
         size = factor(size, levels = c("~10.7K", "~106K", "~515K")))

# ---- Combined table ----------------------------------------------------
tbl <- bench %>%
  select(size, tool, n_rows, median_seconds, median_peak_mem_mb) %>%
  pivot_wider(names_from = tool,
              values_from = c(n_rows, median_seconds, median_peak_mem_mb)) %>%
  transmute(size,
            rows_R        = `n_rows_R (tidytext)`,
            rows_Spark    = `n_rows_Spark MLlib`,
            time_R_s      = `median_seconds_R (tidytext)`,
            time_Spark_s  = `median_seconds_Spark MLlib`,
            time_ratio_Spark_over_R = round(time_Spark_s / time_R_s, 1),
            mem_R_mb      = `median_peak_mem_mb_R (tidytext)`,
            mem_Spark_mb  = `median_peak_mem_mb_Spark MLlib`,
            mem_ratio_Spark_over_R  = round(mem_Spark_mb / mem_R_mb, 1))
write_csv(tbl, file.path(OUT_DIR, "benchmark_combined.csv"))
print(tbl)

# ---- Plot helper ---------------------------------------------------------
plot_metric <- function(yvar, ylab, title, file, fmt) {
  last <- bench %>% filter(size == "~515K")
  p <- ggplot(bench, aes(x = n_rows, y = .data[[yvar]], colour = tool)) +
    geom_line(linewidth = 0.9) +
    geom_point(size = 3, stroke = 1.2, fill = "white", shape = 21) +
    geom_text(aes(label = fmt(.data[[yvar]])), vjust = -1.1, size = 3.4,
              colour = "grey25", show.legend = FALSE) +
    geom_text(data = last, aes(label = tool), hjust = -0.12, size = 3.6,
              fontface = "bold", show.legend = FALSE) +
    scale_x_log10(breaks = c(10676, 105959, 514584),
                  labels = c("~10.7K", "~106K", "~515K"),
                  expand = expansion(mult = c(0.08, 0.35))) +
    scale_y_continuous(limits = c(0, NA), expand = expansion(mult = c(0, 0.15))) +
    scale_colour_manual(values = COLOURS) +
    labs(title = title, x = "Dataset size (rows, log scale)", y = ylab, colour = NULL) +
    theme_minimal(base_size = 12) +
    theme(legend.position = "bottom",
          panel.grid.minor = element_blank(),
          panel.grid.major = element_line(colour = "grey90"),
          plot.title = element_text(face = "bold"))
  ggsave(file.path(OUT_DIR, file), p, width = 7.5, height = 5, dpi = 300, bg = "white")
}

plot_metric("median_seconds", "Median execution time (seconds)",
            "Execution time: R vs Spark", "plot_benchmark_time.png",
            function(v) sprintf("%.2fs", v))
plot_metric("median_peak_mem_mb", "Median peak memory (MB)",
            "Peak memory: R vs Spark", "plot_benchmark_memory.png",
            function(v) sprintf("%.0f MB", v))

cat("\nDone. Output saved in:", normalizePath(OUT_DIR), "\n")
