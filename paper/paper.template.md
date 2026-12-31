---
title: "{{paper_title}}"
author: "Victor Odhiambo Adero"
date: "{{date_text}}"
---

# {{paper_title}}

**Victor Odhiambo Adero** · Independent researcher · ORCID [0009-0004-9707-9954](https://orcid.org/0009-0004-9707-9954)  
Working paper · {{date_text}} · Simulation study with known truth  
{{doi_line}}[Live report]({{base_url}}) · [Code and data]({{repo_url}})

## Abstract

Retail revenue reports often include a "what if" control for discounts: cap the discount and see the revised revenue. Such scenarios usually hold the number of units fixed. That answers an accounting question, but not the one a manager is asking, which is whether a discount paid. I test an open-source retail revenue report on synthetic sales from its own data generator. I extended the generator so that every simulated year comes with the same year without its late-November online promotion, which makes the promotion's true effect known. On the report's published ledger, the promotion ({{promo_discount}}% off, {{promo_lift}}% more units) added {{ledger_true_delta}} currency units (CU) of net revenue. At its default setting, the report's scenario said instead that capping the promotion's discount at {{app_limit}}% would have raised net revenue by {{app_delta}} CU, and the same constant-volume logic, comparing the promotion with routine discounts on the same units, says it cost {{ledger_report_delta_abs}} CU. A rule that holds units fixed can never find that a discount paid, and in {{years_total}} simulated years it never did. I then compare four ways of answering the question from the sales ledger: before and after, a five-week comparison of online with retail sales, a full-year comparison with a term for the two weeks after the promotion, and a design that runs the promotion in two regions only. In the report's own generator, the two channel comparisons and the holdout were close to the truth on average and before and after overstated the lift by {{bias_base_ba_22}} points, but three of the four failed badly in some conditions. A busy week inflated the before-and-after estimate of a {{promo_lift}}% lift to {{mean_busy_ba_22}}%. Customers moving from retail to online inflated the channel comparisons to {{mean_switch_did_22}}%, so they said the promotion paid in almost every year, although it did not. A dip in the two weeks after the promotion fooled every method that stopped at the promotion week. Only the regional holdout stayed close to the truth in every condition studied, although none of them tested its own assumptions. However, its error was nearly three times that of the five-week channel comparison, and it was right about whether a {{promo_lift}}% lift paid in {{correct_base_holdout_22}}% of years. The report now asks how many units a capped line would lose and shows the loss at which a discount ceiling stops adding revenue. All data are synthetic.

**Keywords** · price promotions, discount analysis, retail analytics, promotion evaluation, difference in differences, holdout design, channel switching, post-promotion dip, simulation study, revenue reporting

## 1. Introduction

A small retailer that runs a promotion soon wants to know whether it paid. The answer is rarely in the sales report. A typical report reconciles the books: units times list price gives gross sales, minus discounts gives net revenue, by month, region, channel and product. Many reports add a scenario control, such as a slider that caps the discount on each sales line and shows the revenue the business would have booked. The scenario is easy to build and easy to read. It is also easy to misread. It holds the number of units fixed, so a smaller discount can only add revenue. If a discount brought in customers who would not otherwise have bought, the scenario counts that revenue as lost to the discount rather than earned by it.

Marketing research has long separated the sales bump from a promotion into its sources. Some extra units are bought by customers who would have bought another brand, at another time, in another store or through another channel. Others are genuinely new purchases (Blattberg, Briesch and Fox 1995; van Heerde, Gupta and Wittink 2003). Promotions can also pull sales forward, leaving a dip in the weeks after (van Heerde, Leeflang and Wittink 2000; Macé and Neslin 2004). For the retailer, the gain from a promotion is far from guaranteed (Srinivasan et al. 2004; Ailawadi et al. 2006). Measuring it needs a counterfactual: what the same customers would have bought without the promotion. Large retailers estimate this with experiments or with models built on rich scanner data. A small business has its own sales ledger and the report built on it.

This paper asks what such a business can learn from that ledger, and how badly the report's own scenario can mislead. The object of study is the Victor Analytics retail revenue report, an open-source case study. It takes 8,760 simulated sales lines for 2025 (365 days, four Kenyan regions, two channels and three products) through a Python pipeline, an SQLite database, a browser report and a Power BI guide. Its generator includes an online promotion in the last week of November: {{promo_discount}}% off, with {{promo_lift}}% more units than the same lines would otherwise have sold. Because the generator is known, so is the promotion's effect. I extended the generator so that it can also produce each year without the promotion, using the same random draws. The difference between the two years is the promotion's true effect on net revenue. A test checks that the published ledger is unchanged.

With this known truth I ask four questions:

1. What does the report's discount scenario say about the promotion it contains, and how far is that from the truth?
2. Which simple estimators recover the promotion's lift and its net effect from the ledger, and under which conditions do they fail?
3. How often does each give the right answer to the manager's question, whether the promotion paid, and how far from break-even must a promotion be before the answer is reliable?
4. What should the report show instead?

I re-ran the report's generator for {{years_total}} simulated years, each paired with the same year without the promotion. The years cover a range of true lifts and four conditions: the report's generator, a busy season, channel switching and a post-promotion dip. The study scores the report's rule and four estimators that a retailer could run on a spreadsheet of daily sales. The code, data and results are open, and every number in this paper is computed from them.

## 2. Related work

### 2.1 What a promotion does to sales

A temporary price cut raises sales in the week it runs, often by a large amount (Blattberg, Briesch and Fox 1995). Where the extra units come from decides whether the retailer gains. Some are bought by customers who switched from another brand. In a well-known decomposition of the bump, brand switching accounted for about a third of the unit gain, not the three quarters that elasticity studies had suggested (van Heerde, Gupta and Wittink 2003). Others are bought earlier than they would have been. Customers stockpile, and sales dip before and after the promotion (van Heerde, Leeflang and Wittink 2000; Macé and Neslin 2004). Some are consumed faster, which makes them partly incremental (Ailawadi and Neslin 1998). Customers also move between stores (Kumar and Leone 1988). The effects of a price promotion usually fade within weeks and rarely persist (Pauwels, Hanssens and Siddarth 2002). For a retailer, a promotion's net effect depends on all of these. Studies of retailer promotion profitability find that it is often small or negative (Srinivasan et al. 2004; Ailawadi et al. 2006).

### 2.2 Channels

Retailers that sell both online and in stores face a further source of extra units: customers who move from one channel to the other (Neslin and Shankar 2009; Verhoef, Kannan and Inman 2015). Opening or promoting one channel changes sales in the other (Avery et al. 2012). Price promotions in particular have cross-channel effects, so a promotion run online can draw sales from the stores of the same retailer (Breugelmans and Campo 2016). For measurement, this matters twice. The promotion's net effect must count the lost store sales, and the store sales cannot then serve as an untouched comparison for the online ones.

### 2.3 Measuring a promotion from observational data

Without an experiment, a promotion's effect is estimated by comparing the promoted sales with a stand-in for what would have happened without it (Varian 2016). The simplest stand-in is the period before the promotion. Comparing with another series that did not get the promotion, such as another channel or region, removes shocks that hit both. This is the logic of difference in differences, which assumes that the two series would have moved in parallel without the treatment (Angrist and Pischke 2009; Roth et al. 2023). The assumption fails if the treatment changes the comparison series. That happens when customers move from the comparison series to the treated one, which violates the requirement that one unit's treatment leaves the others unaffected (Imbens and Rubin 2015). Abadie (2005) relaxes the parallel-trends assumption by conditioning on covariates. Synthetic control methods build the comparison from a weighted mix of untreated units (Abadie, Diamond and Hainmueller 2010). Bayesian structural time series predict the counterfactual from control series and the series' own history (Brodersen et al. 2015).

Inference is a separate problem. Standard errors that ignore serial correlation can be far too small (Bertrand, Duflo and Mullainathan 2004; Cameron and Miller 2015). With only a few treated units, conventional inference can fail altogether (Conley and Taber 2011). Even large experiments can struggle to measure the returns to marketing, because the effect is small beside the noise in sales (Lewis and Rao 2015). When observational estimates have been compared with experiments on the same campaigns, they have often missed the experimental answer by a wide margin (Gordon et al. 2019). Randomised holdouts are the standard remedy where they are possible (Kohavi, Tang and Xu 2020).

### 2.4 Simulation studies

A simulation study evaluates methods on data whose generating process is known, so that estimates can be compared with the truth (Morris, White and Crowther 2019). Here the generator is the report's own. The study therefore asks how the methods behave on data built the way the report assumes, and then under three plausible departures from it.

## 3. The report and its data

### 3.1 What the report does

The report runs in the browser from a single CSV file, `data/sales_report.csv`. Each row is one day, region, channel and product, with units, list price and the discount as a fraction of gross sales. A Python pipeline validates every row, prices it in integer cents (gross sales are units times list price, and the discount is rounded half up to the cent) and checks four SQL rollups against the Python totals before publishing. The page filters the {{lines_total}} lines by quarter, region, product and channel. It shows net revenue, gross sales, discounts and units, a monthly chart, the revenue mix and a monthly reconciliation table.

The discount scenario caps the discount on each line at a share of its gross sales and reports the revised net revenue. Its default ceiling is {{app_limit}}%, which is also the routine discount in the data. At this setting the scenario changes exactly {{app_changed}} lines, which are the promotion's lines, and reports that net revenue would have been {{app_delta}} CU higher. The calculation holds units fixed. The page said so: it capped each discount "while keeping quantities and list prices fixed". The repository's documentation also warned that holding quantity fixed "cannot tell us whether changing a promotion would cause more sales". Nothing on the page, however, showed how large that caveat might be.

### 3.2 How the ledger is generated

The generator draws each line's units from a level set by product, region, channel, month, weekday and season, times uniform noise (Table 1). Routine discounts of {{routine_rate}}% fall on a random {{routine_share}}% of lines. The late-November promotion gives every online line from Monday 24 to Sunday 30 November 2025 a {{promo_discount}}% discount and multiplies its units by the promotion lift. That is 84 lines: four regions, three products and seven days. The amounts are generic currency units with no costs, taxes or returns, so "net revenue" is revenue after discounts, not profit.

**Table 1.** The report's data generator. A line's expected units are the product's base units times the region's size, its online or retail share, the month and weekend factors and, for December mugs, the gift factor. The result is then multiplied by noise and rounded.

{{table_generator_md}}

### 3.3 The year without the promotion

To know the promotion's effect, the study needs the same year without it. I changed the generator so that it can produce that year from the same seed. Every line outside the promotion is drawn exactly as before. The promotion's lines get the routine discount process and no extra units. Their routine discounts come from a second random stream, so the main stream stays aligned. Tests confirm that the published ledger did not change by a single byte, that the year without the promotion differs from it in exactly those 84 lines, and that their units differ by the promotion's lift.

On the published ledger, the 84 promotion lines had gross sales of {{ledger_promo_gross}} CU and discounts of {{ledger_promo_discount}} CU, leaving net revenue of {{ledger_promo_net}} CU. Without the promotion, the same lines would have sold {{ledger_without_gross}} CU at list prices and earned {{ledger_without_net}} CU after routine discounts. The promotion therefore added **{{ledger_true_delta}} CU** of net revenue, {{ledger_true_pct}}% more than those lines would otherwise have earned.

The break-even lift follows from the prices. A {{promo_discount}}% discount must sell {{break_even_list}}% more units to earn the revenue of the same lines at list price. Against routine discounting, which takes {{routine_rate}}% off a random {{routine_share}}% of lines ({{routine_avg}}% of gross sales on average), it must sell {{break_even}}% more. Because units are whole numbers, the simulated break-even falls slightly lower, at a nominal lift of {{breakeven_base}}%. A {{promo_lift}}% lift is well above the break-even, so the promotion paid.

## 4. Study design

### 4.1 Simulated years

Each simulated year is a pair: the year with the promotion and the same draws without it. A vectorised version of the generator produces the pairs quickly. A test confirms that, given the generator's own random draws, it reproduces the published ledger's daily totals, the true lift and the true effect exactly. The true lift took the values {{promo_lift}}% (the report's), 0%, 10% and 35%, with {{years}} years for each condition, design and lift. A finer grid from 0% to 40% in steps of 2 points, with {{curve_years}} years each, traces the decision curves. In all, the main study has {{years_total}} paired years. A sensitivity study adds {{sens_total}} more ({{sens_years}} per setting and design). Seeds are fixed, and the full study runs in a few minutes on a laptop.

### 4.2 Conditions

The report's generator is the first condition. It is a favourable one: demand varies only through fixed seasonal factors and independent noise, and the promotion affects nothing but its own lines. Three further conditions each add one departure that the literature in Section 2 suggests is common.

* **Busy season.** Retailers often schedule promotions in weeks that are busy for other reasons. In 2025, for example, the Friday after the fourth Thursday of November, a heavy shopping day in many markets, fell on 28 November, inside the promotion week. In this condition all lines share a daily demand shock that follows an AR(1) process on the log scale (innovation standard deviation {{busy_sd}}, autocorrelation {{busy_phi}}). In addition, every line, online and retail, sells {{busy_surge}}% more in the promotion week.
* **Channel switching.** In the regions where the promotion runs, retail lines lose {{switch_share}}% of their units in the promotion week, to customers who buy online instead.
* **Pull-forward dip.** In the two weeks after the promotion, the promoted online lines sell {{dip_share}}% fewer units, because customers stocked up.

In every condition the counterfactual year has the busy-season shocks and surge but not the switching or the dip, which are effects of the promotion. The true effect therefore counts the lost retail sales and the later dip.

### 4.3 Methods

**The report's rule.** The promotion's units are held fixed, and net revenue is compared with what the same units would have earned at the routine discounts. This is the report's scenario applied to the question of whether the promotion paid. On the ledger it gives {{ledger_report_delta}} CU: the promotion's discounts ({{ledger_promo_discount}} CU) minus the routine discounts the same units would otherwise have had ({{ledger_routine_discount}} CU). When the promotion affects only its own lines in its own week, as in the report's generator, the rule's error equals the net revenue that the promotion's extra units would have earned at the routine discounts, so it is right only when there are no extra units. Under channel switching or a dip, the promotion also costs sales elsewhere or later, which the rule does not count either; those losses offset part of its error. The page itself, at its default {{app_limit}}% ceiling, compares the promotion with a {{app_limit}}% discount rather than with routine discounts, and reports that capping would have raised net revenue by {{app_delta}} CU (Section 3.1). Both comparisons hold units fixed.

The four estimators use only the daily totals that the report shows. Each fits a log-linear regression by ordinary least squares with a weekend term and a promotion-week term β. The estimated lift is exp(β) − 1, and the 95% interval uses t quantiles. The same regression on net revenue gives the change in net revenue: the observed promoted net revenue minus the counterfactual implied by the fit, Σ net × (1 − exp(−β)) over the promotion days.

* **Before and after** regresses log daily online sales on the promotion week and the four weeks before it (35 days, 27 October to 30 November).
* **Online vs retail, five weeks** uses the same 35 days but regresses the log of the online-to-retail ratio. It is a difference in differences, with retail as the comparison series.
* **Online vs retail, full year** regresses the same ratio over all 365 days and adds a term for the two weeks after the promotion. The after term's change in net revenue is added to the promotion week's.
* **Regional holdout** is a different design. The promotion runs online in {{treated}} only, and the comparison is between the total sales (both channels) of those two regions and those of {{control}}, over the four weeks before, the promotion week and the two weeks after (49 days), with an after term. Because it compares totals, it counts lost retail sales automatically. Its lift refers to the promoted regions' total sales, so only its change in net revenue is compared with the others.

The first three estimators use the published design, where the promotion ran online in all four regions. The holdout needs a different design, and its truth is computed for that design.

### 4.4 Truth and measures

The true lift is the promoted lines' gross sales with the promotion divided by their gross sales without it, minus one. This is the lift in units, weighted by list price. The true effect is the difference in total net revenue between the two years of a pair. For each method I report:

* the mean estimate and its bias and root mean squared error (RMSE), for the lift and for the change in net revenue;
* the coverage of the 95% interval for the lift;
* the share of years in which the interval excludes the published design's break-even lift of {{break_even}}%, so that the data settle the decision at the 95% level;
* the share of years in which the method gives the right answer to "did the promotion pay?", meaning that the sign of its estimated change in net revenue matches the sign of the true change.

### 4.5 Software

The study uses Python with NumPy (Harris et al. 2020), SciPy (Virtanen et al. 2020), pandas (McKinney 2010) and Matplotlib (Hunter 2007). `experiments/study.py` simulates the years, `summarize.py` computes the measures, `make_figures.py` draws the figures, and `build_paper.py` and `build_site.py` fill every number into this paper, the brief, the README and the report's website.

## 5. Results

### 5.1 The published ledger

On the ledger the report publishes, the report's rule and the truth disagree on the sign (Table 2, Figure 1). Holding units fixed, the promotion lowered net revenue by {{ledger_report_delta_abs}} CU, and the page's default setting points the same way: it says a {{app_limit}}% cap on the promotion's discount would have added {{app_delta}} CU. In fact it raised it by {{ledger_true_delta}} CU. The difference, {{ledger_report_miss}} CU, is the net revenue of the units the promotion added, at routine discounts.

**Table 2.** The promotion on the published ledger: the truth from the generator, the report's rule and the three estimators that the published design allows. Changes in net revenue are in CU. "Paid?" is the sign of the change.

{{table_ledger_md}}

All three estimators found that the promotion paid, and all three intervals for the lift excluded the break-even of {{break_even}}%. Their estimates of the change in net revenue ranged from {{ledger_did_year_delta}} to {{ledger_ba_delta}} CU, around the true {{ledger_true_delta}}. The full-year comparison found no dip after the promotion (an after-term estimate of {{ledger_did_year_post}}%), which is correct for this generator.

![Two panels. Left: daily online net revenue from late October to mid-December, with the promotion week shaded and a dashed line showing the same days without the promotion, {{gap_min}} to {{gap_max}} CU lower each day. Right: the change in net revenue against the true lift; the true effect rises through zero near {{breakeven_base}}% while the report's rule falls steadily below zero; the ledger's values, +{{ledger_true_delta}} and {{ledger_report_delta}}, are marked at {{promo_lift}}%](../figures/fig1_ledger.png)

*Figure 1. (a) The published ledger's online net revenue around the promotion, and the same days without it. (b) The promotion's change in net revenue in the report's generator (mean of simulated years), as a function of the lift set in the generator, against the report's constant-volume rule. The dashed line marks where the true effect crosses zero. The dots mark the published ledger.*

Figure 1b shows the general pattern. The report's rule is right only when the lift is zero, and then only because there are no extra units to miss. As the lift grows, the rule's answer becomes more negative, because a larger lift means more discounted units. The truth rises through zero at the break-even. The rule cannot say that any discount paid. In none of the {{years_total}} simulated years did it do so.

### 5.2 Estimating the lift

Table 3 and Figure 2 show the estimates of a {{promo_lift}}% lift under the four conditions.

![Dot-and-range chart of lift estimates for four conditions and three methods. Most ranges sit around the true lift of {{promo_lift}}%. Before and after under the busy season is far to the right, around {{mean_busy_ba_22}}%. The two channel comparisons under channel switching sit around {{mean_switch_did_22}}%](../figures/fig2_lift.png)

*Figure 2. Estimates of a {{promo_lift}}% lift by condition and method: the mean and the 5th to 95th percentiles of {{years}} simulated years. The solid line is the true lift and the dashed line the break-even.*

**Table 3.** Estimates of a {{promo_lift}}% lift, {{years}} simulated years per row. Bias and RMSE are in percentage points of lift. The last column is the share of years whose 95% interval excludes the published design's break-even lift of {{break_even}}%. Under channel switching the true break-even is {{breakeven_switch}}%, so there the channel comparisons' high shares are confident wrong answers.

{{table_lift_md}}

In the report's generator, both channel comparisons were nearly unbiased, and their 95% intervals covered the true lift in {{cov_base_did_22}}% and {{cov_base_did_year_22}}% of years. Before and after overstated the lift by {{bias_base_ba_22}} points. The four weeks before the promotion include five days of October, when sales are seasonally lower than in November, and the regression has no term for this. Its estimates varied less from year to year, so its RMSE ({{rmse_base_ba_22}} points) was similar to the channel comparisons' ({{rmse_base_did_22}} and {{rmse_base_did_year_22}}).

The busy season broke before and after. A {{busy_surge}}% surge across all lines in the promotion week raised its mean estimate to {{mean_busy_ba_22}}%, and its interval covered the truth in only {{cov_busy_ba_22}}% of years. The channel comparisons were untouched, by construction: the shocks and the surge hit online and retail alike and cancel exactly in the ratio. Channel switching broke the channel comparisons instead. When retail lost {{switch_share}}% of its units in the promotion week, the online-to-retail ratio rose for two reasons, and the estimated lift rose to {{mean_switch_did_22}}%. Their intervals covered the truth in {{cov_switch_did_22}}% and {{cov_switch_did_year_22}}% of years. Before and after, which ignores retail, estimated the online lift as well as in the base condition. The pull-forward dip did not affect any lift estimate, since it comes after the promotion week.

Even a nearly unbiased estimate often failed to settle the decision. With the true lift at {{promo_lift}}%, 9 points above the break-even, the five-week channel comparison's interval excluded the break-even in only {{settled_base_did_22}}% of years, and the full-year comparison's in {{settled_base_did_year_22}}%. One promotion week is little data. The intervals were about {{width_base_did_22}} points wide for the five-week comparison and {{width_base_did_year_22}} for the full-year comparison.

### 5.3 Did it pay?

A manager needs the sign of the change in net revenue more than the size of the lift. Table 4 gives the share of years in which each method got the sign right, at four lifts. Figure 3 shows the full range of lifts.

![Four small panels, one per condition, showing the share of years with the right answer against the lift set in the generator, from 0 to 40%. The report's rule is a step from 100% to 0% at the break-even. In the report's generator, the estimators dip towards 50% near the break-even and recover on both sides. Under the busy season, before and after is right in at most 7% of years below the break-even. Under channel switching, both channel comparisons are wrong in most years from about 6% to 22% lift. Under the dip, before and after and the five-week comparison fall to near 0% from about 20% lift, while the full-year comparison and the holdout stay near 100%](../figures/fig3_decisions.png)

*Figure 3. Share of simulated years in which each method answers "did the promotion pay?" correctly, against the lift set in the generator ({{curve_years}} or {{years}} years per point). The dashed vertical line marks the true break-even lift in each condition. Under the pull-forward dip the promotion loses money at every lift shown.*

**Table 4.** Share of simulated years (%) in which each method's change in net revenue has the same sign as the true change, by condition and the lift set in the generator. The true effects are means over the simulated years, for the published design (all regions) and for the holdout design (two regions). Each method is judged against the truth for its own design.

{{table_decisions_md}}

**The report's rule** was right whenever the promotion lost money and wrong whenever it paid, in every condition. It was right {{correct_switch_report_22}}% of the time under channel switching and {{correct_dip_report_22}}% under the dip only because those promotions really did lose money.

**In the report's generator** the estimators did well away from the break-even. At a true lift of {{promo_lift}}%, before and after was right in {{correct_base_ba_22}}% of years and the five-week channel comparison in {{correct_base_did_22}}%. Close to the break-even, every method approached a coin toss (Figure 3). At a 10% lift, which loses {{truedelta_base_did_10_abs}} CU on average, the five-week comparison was right in {{correct_base_did_10}}% of years and before and after in {{correct_base_ba_10}}%. Across the lifts at least 5 points from the break-even, the five-week comparison was right in at least {{far_base_did}}% of years.

**Errors in the lift became wrong decisions.** In the busy season, before and after said that a promotion with no lift at all had paid in {{correct_busy_ba_0_wrong}}% of years. With channel switching, the true break-even rises to a lift of {{breakeven_switch}}%, because the extra online units partly come from the stores. A {{promo_lift}}% lift then loses {{truedelta_switch_abs}} CU, but both channel comparisons said it paid in almost every year, as did before and after. With the pull-forward dip, the promotion lost money at every lift studied, {{truedelta_dip_abs}} CU at a {{promo_lift}}% lift. Before and after and the five-week comparison stop at the promotion week, so the larger the lift, the more often they said it paid; from a lift of 20%, they said so in nearly every year. The full-year comparison's after term caught the dip and was right in {{correct_dip_did_year_22}}% of years.

**Precision has a price.** The full-year comparison and the holdout look beyond the promotion week, and that costs precision when there is nothing to find. In the report's generator, the full-year comparison's error in the change in net revenue (RMSE {{drmse_base_did_year_22}} CU) was about twice the five-week comparison's ({{drmse_base_did_22}} CU), because it also estimates an after effect. The holdout's error was nearly three times as large ({{drmse_base_holdout_22}} CU). It promotes in only two regions and compares their total sales, which are noisier than the online sales alone. Because its true effect is also smaller ({{truedelta_base_holdout_22}} CU against {{truedelta_base_did_22}}), its error relative to the effect was about {{relrmse_ratio}} times the five-week comparison's. As a result it was right about a {{promo_lift}}% lift in only {{correct_base_holdout_22}}% of years, and in at least {{far_base_holdout}}% of years at lifts at least 5 points from the break-even. In exchange, it was the only method that stayed close to the truth under all four conditions, none of which tested its own assumptions (Section 7).

### 5.4 How strong must a problem be?

The conditions in Sections 5.2 and 5.3 have one size each. The sensitivity study varies each one separately at the report's lift of {{promo_lift}}%: a surge of {{sens_surge_values}}%, channel switching of {{sens_switch_values}}%, and dips of the same sizes. The surge runs vary the surge alone, without the busy season's daily shocks. Table 5 and Figure 4 show the results.

**Table 5.** Share of years (%) with the right answer about whether a {{promo_lift}}% lift paid, as one condition is strengthened, {{sens_years}} years per row and design. The true effect is for the published design. The holdout is judged against its own design's truth.

{{table_sensitivity_md}}

The before-and-after error grew steadily with the surge, from {{sens_surge_10_ba_liftbias}} points of lift at a 10% surge to {{sens_surge_50_ba_liftbias}} points at 50%. Because the promotion paid at every surge, its decisions stayed right, but it overstated the gain by up to {{sens_surge_50_ba_rel}}% of the promotion week's net revenue. Channel switching of about {{flip_switch}}% was enough to turn the promotion's true effect negative. From 10% switching on, both channel comparisons said it paid in virtually every year. A dip of about {{flip_dip}}% for two weeks erased the promotion's gain. From 5% on, before and after and the five-week comparison were wrong in nearly every year. The full-year comparison stayed close to unbiased under the surge and the dip but not under switching. The holdout's mean error stayed within 2% of the promotion week's net revenue under every setting.

![Three panels showing each method's mean error, as a share of the promotion week's net revenue, against the strength of a surge, of channel switching and of a dip. The holdout stays near zero in all three. Both channel comparisons stay near zero under the surge and climb steeply with switching. Under the dip, the full-year comparison stays near zero while the five-week comparison climbs steeply. Before and after climbs in all three. The report's rule starts at about {{sens_surge_0_report_rel}}% and moves with switching and the dip because the truth falls. Shading marks where the promotion truly loses money](../figures/fig4_sensitivity.png)

*Figure 4. Mean error of each method's change in net revenue, as a share of the promotion week's net revenue, as one condition is strengthened at a true lift of {{promo_lift}}%. Shading marks the settings in which the promotion truly loses money. The two channel comparisons overlap under switching.*

## 6. Discussion

### 6.1 What changed in the report

The study led to three changes in the report. First, the discount scenario now has a second control, "units lost on capped lines". It sets the share of units the capped lines would lose because their discount is smaller, and the revised net revenue reflects it. At zero the scenario is the old constant-volume one, and the page says so in the result. Second, the page shows the break-even loss: the share of units the capped lines can lose before the ceiling lowers net revenue. At the default ceiling of {{app_limit}}% this is {{app_breakeven}}%. For comparison, removing the promotion altogether would lose {{app_true_loss}}% of those lines' units in the generator. A 5% discount would presumably keep some of the promotion's extra units, and the generator does not say how many, which is why the page asks rather than assumes. Third, the page links to a short summary of this study. The ledger, the pipeline and the reconciliation are unchanged.

### 6.2 Advice for small retailers

Five practical points follow, with the caveat that they come from one synthetic generator.

1. **Do not read a constant-volume discount scenario as an answer to whether the discount paid.** It can only say that discounts cost money. Ask instead how many units a smaller discount would lose, and compare that with the break-even loss.
2. **Work out the break-even lift before the promotion.** At list prices, a discount of d must sell 1/(1 − d) − 1 more units to keep revenue: {{break_even_list}}% for {{promo_discount}}% off. With costs, the bar is higher.
3. **Compare with a series that the promotion does not touch, and check that it really does not.** Another channel removes seasonal and busy-week shocks that fool before-and-after comparisons, as long as those shocks hit both channels alike and customers do not move between the channels. If store sales fell during an online promotion, the comparison overstates the gain.
4. **Look at the weeks after the promotion.** A dip after the promotion can erase the gain. Methods that stop at the promotion week cannot see it.
5. **Hold out regions or stores when possible, and plan for enough data.** A holdout was the only design that was robust to every condition studied here, but one week in two regions was not enough to give a reliable answer for a promotion 9 points above break-even. More regions, longer promotions or several promotions pooled together would be needed (Lewis and Rao 2015; Kohavi, Tang and Xu 2020).

## 7. Limitations

The data are synthetic, from one simple generator. Effects are multiplicative and identical across regions and products, and noise is independent across lines. Real sales have richer patterns, and the methods' errors there are likely to be larger. The conditions and their sizes are my choices. They are meant to be plausible, not estimates, and the sensitivity study shows how the conclusions change with their size. The data have no costs, so the study measures net revenue, not profit. A promotion that adds revenue can still lose margin.

The estimators are deliberately simple: ordinary least squares on daily totals, with standard errors that ignore serial correlation. Their intervals happened to have close to nominal coverage here, because the generator's noise is independent from day to day, apart from the busy-season shocks, which cancel in the ratios. On real data, serial correlation (Newey and West 1987; Bertrand, Duflo and Mullainathan 2004) and the small number of treated regions (Conley and Taber 2011) would call for more careful inference. Richer methods, such as synthetic controls or structural time-series models (Abadie, Diamond and Hainmueller 2010; Brodersen et al. 2015), may do better than these. The holdout assumes that the promotion does not spill across regions, for example through online orders delivered elsewhere.

Some of the robustness results hold by construction. The busy-season shocks and surge are the same in both channels and in every region, so the ratio methods cancel them exactly; shocks that differed between channels or regions would bias the channel comparisons and the holdout too. The full-year comparison's after term covers exactly the two weeks of the simulated dip, so a longer dip would partly escape it. And no condition tests the holdout's own assumptions, such as shocks that hit the promoted regions but not the others, or spillover between regions.

Finally, the report's default scenario caps the promotion at the routine 5% rather than removing it. The generator does not specify how many units a 5% discount would sell, so the study compares the promotion only with its absence.

## 8. Conclusion

A sales report's discount scenario that holds units fixed answers an accounting question. Read as an answer to whether a discount paid, it is wrong in a predictable direction. On the report's own ledger, that logic turned a gain of {{ledger_true_delta}} CU into a loss of {{ledger_report_delta_abs}} CU, and the page's default setting said a smaller discount would have added {{app_delta}} CU. Estimators that compare the promoted sales with a stand-in for the counterfactual can do much better, but three of the four fail under a condition that is common in retail. Before and after is fooled by a busy week, a channel comparison by customers who switch channels, and any method that stops at the promotion week by a later dip. A holdout design avoided all three traps here, at the cost of precision, though this study did not test its own assumptions. The report now asks how many units a smaller discount would lose and shows the break-even, so its scenario no longer answers a question it cannot answer.

## Data and code availability

The report, the data generator, the study code, the saved results and the scripts that produce every number, table and figure in this paper are at {{repo_url}}. The code is under the MIT licence; the paper, figures, synthetic data and saved results are under CC BY 4.0. `python experiments/study.py` reruns the simulations from their seeds, and `python experiments/summarize.py`, `make_figures.py`, `build_paper.py` and `build_site.py` rebuild the tables, figures, paper and website. The report runs at {{base_url}}. All data are synthetic; no real sales, customers or personal data were used.

**Use of AI tools.** An AI assistant helped write the code, draw the figures and draft the text. The study design, the interpretation and the final text are the author's responsibility. Every number in the paper is computed by the scripts in the repository from the saved results, and every reference was checked against its publisher's record.

**Funding and competing interests.** None.

## References

Abadie, A. (2005). Semiparametric difference-in-differences estimators. *The Review of Economic Studies*, 72(1), 1–19. https://doi.org/10.1111/0034-6527.00321

Abadie, A., Diamond, A., & Hainmueller, J. (2010). Synthetic control methods for comparative case studies: Estimating the effect of California's tobacco control program. *Journal of the American Statistical Association*, 105(490), 493–505. https://doi.org/10.1198/jasa.2009.ap08746

Ailawadi, K. L., Harlam, B. A., César, J., & Trounce, D. (2006). Promotion profitability for a retailer: The role of promotion, brand, category, and store characteristics. *Journal of Marketing Research*, 43(4), 518–535. https://doi.org/10.1509/jmkr.43.4.518

Ailawadi, K. L., & Neslin, S. A. (1998). The effect of promotion on consumption: Buying more and consuming it faster. *Journal of Marketing Research*, 35(3), 390–398. https://doi.org/10.1177/002224379803500309

Angrist, J. D., & Pischke, J.-S. (2009). *Mostly harmless econometrics: An empiricist's companion*. Princeton University Press. https://doi.org/10.1515/9781400829828

Avery, J., Steenburgh, T. J., Deighton, J., & Caravella, M. (2012). Adding bricks to clicks: Predicting the patterns of cross-channel elasticities over time. *Journal of Marketing*, 76(3), 96–111. https://doi.org/10.1509/jm.09.0081

Bertrand, M., Duflo, E., & Mullainathan, S. (2004). How much should we trust differences-in-differences estimates? *The Quarterly Journal of Economics*, 119(1), 249–275. https://doi.org/10.1162/003355304772839588

Blattberg, R. C., Briesch, R., & Fox, E. J. (1995). How promotions work. *Marketing Science*, 14(3, Suppl.), G122–G132. https://doi.org/10.1287/mksc.14.3.G122

Breugelmans, E., & Campo, K. (2016). Cross-channel effects of price promotions: An empirical analysis of the multi-channel grocery retail sector. *Journal of Retailing*, 92(3), 333–351. https://doi.org/10.1016/j.jretai.2016.02.003

Cameron, A. C., & Miller, D. L. (2015). A practitioner's guide to cluster-robust inference. *Journal of Human Resources*, 50(2), 317–372. https://doi.org/10.3368/jhr.50.2.317

Conley, T. G., & Taber, C. R. (2011). Inference with "difference in differences" with a small number of policy changes. *The Review of Economics and Statistics*, 93(1), 113–125. https://doi.org/10.1162/REST_a_00049

Gordon, B. R., Zettelmeyer, F., Bhargava, N., & Chapsky, D. (2019). A comparison of approaches to advertising measurement: Evidence from big field experiments at Facebook. *Marketing Science*, 38(2), 193–225. https://doi.org/10.1287/mksc.2018.1135

Harris, C. R., Millman, K. J., van der Walt, S. J., Gommers, R., Virtanen, P., Cournapeau, D., et al. (2020). Array programming with NumPy. *Nature*, 585(7825), 357–362. https://doi.org/10.1038/s41586-020-2649-2

Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. *Computing in Science & Engineering*, 9(3), 90–95. https://doi.org/10.1109/MCSE.2007.55

Imbens, G. W., & Rubin, D. B. (2015). *Causal inference for statistics, social, and biomedical sciences: An introduction*. Cambridge University Press. https://doi.org/10.1017/CBO9781139025751

Kohavi, R., Tang, D., & Xu, Y. (2020). *Trustworthy online controlled experiments: A practical guide to A/B testing*. Cambridge University Press. https://doi.org/10.1017/9781108653985

Kumar, V., & Leone, R. P. (1988). Measuring the effect of retail store promotions on brand and store substitution. *Journal of Marketing Research*, 25(2), 178–185. https://doi.org/10.1177/002224378802500206

Lewis, R. A., & Rao, J. M. (2015). The unfavorable economics of measuring the returns to advertising. *The Quarterly Journal of Economics*, 130(4), 1941–1973. https://doi.org/10.1093/qje/qjv023

Macé, S., & Neslin, S. A. (2004). The determinants of pre- and postpromotion dips in sales of frequently purchased goods. *Journal of Marketing Research*, 41(3), 339–350. https://doi.org/10.1509/jmkr.41.3.339.35992

McKinney, W. (2010). Data structures for statistical computing in Python. In *Proceedings of the 9th Python in Science Conference* (pp. 56–61). https://doi.org/10.25080/Majora-92bf1922-00a

Morris, T. P., White, I. R., & Crowther, M. J. (2019). Using simulation studies to evaluate statistical methods. *Statistics in Medicine*, 38(11), 2074–2102. https://doi.org/10.1002/sim.8086

Neslin, S. A., & Shankar, V. (2009). Key issues in multichannel customer management: Current knowledge and future directions. *Journal of Interactive Marketing*, 23(1), 70–81. https://doi.org/10.1016/j.intmar.2008.10.005

Newey, W. K., & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica*, 55(3), 703–708. https://doi.org/10.2307/1913610

Pauwels, K., Hanssens, D. M., & Siddarth, S. (2002). The long-term effects of price promotions on category incidence, brand choice, and purchase quantity. *Journal of Marketing Research*, 39(4), 421–439. https://doi.org/10.1509/jmkr.39.4.421.19114

Roth, J., Sant'Anna, P. H. C., Bilinski, A., & Poe, J. (2023). What's trending in difference-in-differences? A synthesis of the recent econometrics literature. *Journal of Econometrics*, 235(2), 2218–2244. https://doi.org/10.1016/j.jeconom.2023.03.008

Srinivasan, S., Pauwels, K., Hanssens, D. M., & Dekimpe, M. G. (2004). Do promotions benefit manufacturers, retailers, or both? *Management Science*, 50(5), 617–629. https://doi.org/10.1287/mnsc.1040.0225

van Heerde, H. J., Gupta, S., & Wittink, D. R. (2003). Is 75% of the sales promotion bump due to brand switching? No, only 33% is. *Journal of Marketing Research*, 40(4), 481–491. https://doi.org/10.1509/jmkr.40.4.481.19386

van Heerde, H. J., Leeflang, P. S. H., & Wittink, D. R. (2000). The estimation of pre- and postpromotion dips with store-level scanner data. *Journal of Marketing Research*, 37(3), 383–395. https://doi.org/10.1509/jmkr.37.3.383.18782

Varian, H. R. (2016). Causal inference in economics and marketing. *Proceedings of the National Academy of Sciences*, 113(27), 7310–7315. https://doi.org/10.1073/pnas.1510479113

Verhoef, P. C., Kannan, P. K., & Inman, J. J. (2015). From multi-channel retailing to omni-channel retailing. *Journal of Retailing*, 91(2), 174–181. https://doi.org/10.1016/j.jretai.2015.02.005

Virtanen, P., Gommers, R., Oliphant, T. E., Haberland, M., Reddy, T., Cournapeau, D., et al. (2020). SciPy 1.0: Fundamental algorithms for scientific computing in Python. *Nature Methods*, 17(3), 261–272. https://doi.org/10.1038/s41592-019-0686-2
