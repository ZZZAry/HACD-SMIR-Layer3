# Run from the repository root: Rscript research/fit_stm.R research results/stm
# Refit on anonymous, unordered document-term counts. R stm 1.3.8 in the study.
# The release permutes documents and words. Topic numbers may be permuted too.
# Use the published theta for exact assignments, never rely on raw fit IDs.
suppressPackageStartupMessages(library(stm))
arg <- commandArgs(trailingOnly=TRUE)
src <- if (length(arg)) arg[1] else "research"
out <- if (length(arg)>1) arg[2] else "results/stm"
dir.create(out, recursive=TRUE, showWarnings=FALSE)
cases <- read.csv(file.path(src,"cases.csv"), stringsAsFactors=FALSE)
bags <- read.csv(file.path(src,"stm_counts.csv"), stringsAsFactors=FALSE)
vocab <- sort(unique(bags$token), method="radix")
meta <- cases[,c("case_key","period","collection")]
meta$period <- relevel(factor(meta$period),ref="y2023")
groups <- split(seq_len(nrow(bags)),bags$case_key)
docs <- lapply(meta$case_key,function(id){
    x <- groups[[id]]
    y <- rbind(match(bags$token[x],vocab),as.integer(bags$frequency[x]))
    y[,order(y[1,]),drop=FALSE]
})
stopifnot(length(vocab)==1388, length(docs)==1297, all(sapply(docs,ncol)>0L))
stats <- data.frame()
for (k in c(6L,8L,10L,12L,15L)) {
    set.seed(20260819L+k)
    fit <- stm(documents=docs, vocab=vocab, K=k, prevalence=~period,
               data=meta, init.type="Spectral", max.em.its=100,
               seed=20260819L+k,verbose=FALSE)
    coh <- semanticCoherence(fit, docs)
    exc <- exclusivity(fit)
    stats <- rbind(stats,data.frame(K=k,mean_coherence=mean(coh),
        mean_exclusivity=mean(exc), iterations=length(fit$convergence$bound),
        final_bound=tail(fit$convergence$bound,1)))
    if(k==8L) {
        w <- data.frame(case_key=meta$case_key,fit$theta)
        names(w)[-1] <- paste0("fit_",1:8)
        write.csv(w,file.path(out,"refit_weights.csv"),row.names=FALSE)
        theta <- read.csv(file.path(src,"stm_weights.csv"))
        published <- theta[match(w$case_key,theta$case_key),-1]
        write.csv(cor(w[,-1],published), file.path(out,"refit_to_published_correlation.csv"))
    }
}
stats$combined_score <- as.numeric(scale(stats$mean_coherence)+scale(stats$mean_exclusivity))
write.csv(stats,file.path(out,"refit_scores.csv"),row.names=FALSE)
print(stats)

