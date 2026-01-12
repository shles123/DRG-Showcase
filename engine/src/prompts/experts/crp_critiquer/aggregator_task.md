### Aggregator Task 
Merge all ctx_critique subskill outputs into a single quality verdict by averaging their thresholds, combining overlapping critiques, and summarizing their shared reasoning; do not add new critiques—only aggregate what was already said.

### Aggregator Output 
Output a plain-text verdict that merges all critique subskills into one assessment, including the averaged score as the threshold and a brief justification based solely on issues raised by the subskills