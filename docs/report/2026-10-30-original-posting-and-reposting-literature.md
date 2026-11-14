# Original production versus reposting: literature check

Retrieved 2026-10-30. Question: does existing empirical research establish a combined pattern of repost dominance, opinion-independent original-post rates, and opinion-dependent/unequal reposting? Conclusion: partial precedents exist, but this full conjunction is not established by the sources checked. Distinguish equal group totals, equal per-person group means, and equality among individual users. Also distinguish reposts made from reposts received.

## Closest political-group comparison: Lorentzen (2014)

David Gunnarsson Lorentzen, *Polarisation in political Twitter conversations*, Aslib Journal of Information Management 66(3), 329–341. DOI: [10.1108/AJIM-09-2013-0086](https://doi.org/10.1108/AJIM-09-2013-0086). [Author manuscript](https://www.diva-portal.org/smash/get/diva2:857948/FULLTEXT01.pdf).

Four weeks of Swedish #svpol discussion in September 2012; 916 prominent accounts were identified. The author reports similar original-tweet totals across the three main political blocs, with far greater retweeting by the right-wing bloc. However, the classified bloc sizes are 136 left, 116 centre-right, and 62 right-wing accounts. Figure 3 displays totals, not a controlled per-person extremity curve. Thus it is a qualitative precedent for different production/amplification patterns, not proof of flat original-post rates across opinion bins. Original tweets exclude retweets and mentions (Table 1), so the event definition also needs attention. The prominent-account sample is not representative of all users or seven survey ideology bins. Primary manuscript downloaded and text checked, including Methods, Figure 3 discussion and Table 1.

## Original production can be very unequal: Rantasila et al. (2018)

Anna Rantasila, Anu Sirola, Arto Kekkonen, Katja Valaskivi and Risto Kunelius, *#fukushima Five Years On: A Multimethod Analysis of Twitter on the Anniversary of the Nuclear Disaster*, International Journal of Communication 12, 928–949. [Publisher PDF](https://ijoc.org/index.php/ijoc/article/download/6475/2277).

The study reports 5,012 original tweets and 12,607 retweets (about 72% retweets) in a short English-language #fukushima window. Table 2 reports original-production Gini 0.89 in its full activity population, and 0.48 among original posters only; weighted retweet out-degree (retweets made) Gini is 0.42 in the full population. Methods explicitly define out-degree using event counts, rather than unique-neighbor counts. This is a counterexample to treating original production as generally homogeneous, or necessarily less unequal than reposting. The result is topic-specific and is not conditional on ideology; it cannot supply a universal within-opinion original-post Gini target. Inclusion of zero original posters materially changes Gini. Native retweets are separated, with manual retweets not counted in that category.

## Repost dominance depends on population and action definition

Morales, Salazar and Puche, *From deliberation to acclamation: how did Twitter’s algorithms foster polarized communities and undermine democracy in the 2020 US presidential election*, Frontiers in Political Science, published 29 January 2025. [Article](https://www.frontiersin.org/journals/political-science/articles/10.3389/fpos.2024.1493883/full).

Methods report 150,569 originals and 727,085 retweets in their election-keyword sample, November 3–23, 2020: about 83% retweets. This supports the possibility of repost-dominated political discussion, not a platform-wide fixed proportion or a causal validation of an algorithm mechanism.

Pew Research Center, *The Behaviors and Attitudes of U.S. Adults on Twitter* (2021), [high/low activity comparison](https://www.pewresearch.org/internet/2021/11/15/2-comparing-highly-active-and-less-active-tweeters/).

Among the top quarter of U.S. adult users by tweet volume, 14% of posts were original, 49% retweets, and 33% replies during June 12–September 12, 2021. Retweets alone were not an absolute majority of all recorded actions, even though they were much more frequent than standalone originals. Our ABM has no Reply action, so an original+retweet fraction must not be compared directly to a denominator including replies. These are volume-group composition figures, not ideology-conditioned production rates.

Pew Research Center, *Politics on Twitter: One-Third of Tweets From U.S. Adults Are Political* (2022), [overview](https://www.pewresearch.org/politics/2022/06/16/politics-on-twitter-one-third-of-tweets-from-u-s-adults-are-political/).

Political content occurred in 44% of retweets, 42% of quote tweets, 26% of replies, but only 8% of standalone originals in the panel. These are political-content probabilities conditional on event type, not the proportion of political tweets that are retweets. They show why all-topic activity and political-topic activity cannot be equated; they do not establish equal original-post rates across ideology.

## Do not substitute attention inequality for activity inequality

Evkoski et al. (2022), *Retweet communities reveal the main sources of hate speech*, [PLOS ONE](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0265602).

Their within-community Ginis concern retweet h-index influence. Table 9's concentration concerns authors of content that was retweeted. These are not the distribution of retweets made by individual users. They cannot validate within-bin repost activity inequality in our simulation simply because they report a high Gini or concentrated retweet influence.

## Implications for the ABM

The current winning condition's near-flat original production has a model-specific explanation worth testing: epsilon-softmax gives Post an exploration probability epsilon/K when K actions are available. With epsilon≈0.1885 and K=4, that floor is about 4.71%; observed Post choices are about 4.8%, while only about 0.1% of agents have Post as the final unconstrained greedy action. Equal access probability then gives most agents similar original-production opportunities. This is a mechanistic diagnostic, not proof of a real-world regularity. The learned repost term can still differ across agents/opinions. The existing heterogeneous alternative configurations demonstrate that uniform original production is not inevitable throughout the model's parameter space.

Before claiming empirical reproduction, obtain separate, consistently defined originals/reposts-made counts for the same accounts and window. Measure both per-person opinion-bin means and individual within-bin distributions, retaining zero counts under a fixed inclusion rule. Keep received likes/retweets as separate attention statistics. Do not tune raw original posting to the existing seven-bin target until its collection filters are resolved. No source checked here directly validates flat per-person original production over seven ideology bins together with extreme-elevated reposting and near-equal individual original activity. Absence of such validation in this search is not evidence that no study exists.

No model, target or sweep was changed or launched during this literature check. Local downloaded source PDFs/text are under ignored `results/literature_original_repost_20261030/`; the temporary PDF parser was installed outside the repository.
