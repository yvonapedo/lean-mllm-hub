"""What gets collected and how it is labelled. This is the file to edit when tuning the hub."""
import re

# ---------------------------------------------------------------- arXiv queries
_MLLM = ('(abs:"vision-language" OR abs:"multimodal large language" OR abs:MLLM OR abs:MLLMs OR abs:VLM OR abs:VLMs '
         'OR abs:LVLM OR abs:LVLMs OR abs:"large multimodal" OR abs:"video large language" OR abs:"vision-language-action")')
QUERIES = [
    '(abs:"token pruning" OR abs:"token reduction" OR abs:"token compression" OR abs:"token merging" '
    'OR abs:"token selection" OR abs:"token dropping" OR abs:"token sparsification") AND ' + _MLLM,
    '(abs:"visual tokens" OR abs:"vision tokens") AND (abs:prune OR abs:pruning OR abs:compress OR abs:compression '
    'OR abs:redundancy OR abs:redundant) AND ' + _MLLM,
    '(ti:compact OR ti:tiny OR ti:small OR ti:lightweight OR ti:mobile OR ti:"on-device" OR ti:edge OR ti:nano '
    'OR ti:mini OR ti:efficient) AND ' + _MLLM,
    '(ti:distillation OR ti:distilling OR ti:quantization OR ti:quantized OR ti:"mixture-of-experts" OR ti:mamba '
    'OR ti:accelerating OR ti:fast) AND ' + _MLLM,
]

# ---------------------------------------------------------------- relevance
def rx(pattern):
    return re.compile(pattern, re.I)

MODEL = (r"vision[- ]language|visual[- ]language|multi-?modal (?:large )?(?:language )?(?:model|llm)|large multi-?modal"
         r"|\bM-?LLMs?\b|\bL?VLMs?\b|\bLMMs?\b|\bVLAs?\b|\bVLA-|-VLA\b|-VLM\b|vid(?:eo)?-?\s?(?:large language|LLMs?)"
         r"|vision[- ]language[- ]action|omni-?modal|multi-?modal llm")
MODEL_RX = rx(MODEL)
VLA_RX = rx(r"vision[- ]language[- ]action|\bVLAs?\b|VLA\b")
VIDEO_RX = rx(r"\bvideos?\b|streaming|video-?llm")

_OP = r"(?:prun\w*|reduc\w*|compress\w*|merg\w*|drop\w*|select\w*|spars\w*|condens\w*|withdraw\w*|cach\w*|rout\w*|skip\w*)"
_TOK = r"(?:visual|vision|image|video|multi-?modal|patch|spatio-?temporal)[- ]tokens?"
TOKEN_RX = rx(r"%s[- ](?:\w+[- ]){0,2}%s|%s (?:of |the |redundant |uninformative ){0,3}%s|token[- ](?:pruning|reduction|compression|merging|dropping|sparsification)" % (_TOK, _OP, _OP, _TOK))
REDUNDANCY_TITLE_RX = rx(r"(?:visual|vision|video) (?:token )?redundancy")
TOKEN_TITLE_RX = rx(r"\btokens?\b|prun|compress|merg|spars|redundan|\bdrop|condens|coarse|efficien|accelerat|fast|speed|budget|less is|fewer")

_ADJ = (r"(?:compact|tiny|small(?:er)?|smol|lightweight|light-weight|on[- ]device|edge|nano|mini|efficient|fast(?:er)?|real[- ]time"
        r"|low[- ]latency|low[- ]cost|resource[- ]constrained|affordable|mobile|sub-?\d*b|\d(?:\.\d+)?b)")
# "Small and efficient multimodal models", but not "hazard detection with small VLMs".
SMALL_MODEL_RX = rx(r"\b%s\b[\s,&-]+(?:[\w\-/]+[\s,]+){0,4}?(?:%s)" % (_ADJ, MODEL))
USED_AS_TOOL_RX = rx(r"\b(?:with|using|via|through|by|leveraging|from|integrat\w+)\s+(?:an? |the )?(?:[\w-]+\s+){0,3}?(?:%s)" % MODEL)
# Efficiency of running the model: inference, deployment, encoders, devices.
RUN_RX = rx(r"model for (?:affordable|efficient|fast|edge|mobile|on-device)|efficiency limits|"
            r"\b(?:efficient|fast(?:er)?|accelerat\w+|real[- ]time|low[- ]latency|speed\w*)\b.{0,60}\b(?:inference|deployment|serving|decoding|encod\w+|architecture|execution)"
            r"|\b(?:mobile|edge|embedded)[- ](?:devices?|deployment|gpus?|hardware)|on[- ]device|mobile v|mobile-?vl|\blightweight vla|tinyv|nanov|tiny-?gpt")
COMPRESS_TITLE_RX = rx(r"quanti[sz]|\b[1-4]-bit|\b1-?bit|layer[- ]skip|skipping|early[- ]exit|speculative|\bpruning\b|\baccelerat|model compression|\bspars")
DISTILL_RX = rx(r"distill|\bKD\b|student")
ARCH_RX = rx(r"\bmamba\b|state[- ]space|mixture[- ]of[- ]experts|\bmoe\b|encoder-free|linear attention")
# What may follow "... model for" when the paper is still about the model.
MODEL_FOR_RX = rx(r"(?:%s)s?\)?\s+for\s+(?!(?:[\w-]+\s+){0,4}?(?:efficien\w*|edge|mobile|on-device|robot\w*|manipulation|control|affordable|fast|real-time|general|embodied|autonomous|low-))" % MODEL)
CONNECTOR_RX = rx(r"projector|connector|matryoshka|nested|resampler|quer(?:y|ies) tokens?|variable[- ]length|one (?:vision )?token|vision compression|compressor")
CONNECTOR_ABS_RX = rx(r"(?:visual|vision|efficient|novel|new) (?:projector|connector|resampler)|matryoshka|learnable quer(?:y|ies)")
SMALL_STUDENT_RX = rx(r"(?:small|compact|lightweight|tiny|efficient|student)\w*[ -](?:[\w-]+ ){0,3}?(?:%s)|edge devices?|on-device|smaller (?:models?|students?)|student (?:model|vlm|mllm)|model compression" % MODEL)
SIZE_ABS_RX = rx(r"edge devices?|on[- ]device|mobile devices?|lightweight|light-weight|compact (?:vision|multi|model|vlm|mllm|vla|architecture)"
                 r"|small (?:vision|multi|vlm|mllm|vla)|smaller models?|resource[- ]constrained|\b\d+(?:\.\d+)?\s?[MB][- ]?(?:param|model)"
                 r"|model size|inference (?:speed|latency|cost|efficiency|acceleration)|memory footprint|real[- ]time|low[- ]latency|computational cost|consumer")
# Titles about something else that share the vocabulary.
OFF_TOPIC_RX = rx(r"prompt compression|context compression for (?:text|agents)|dataset (?:distillation|pruning|condensation)|data (?:pruning|selection)|coreset"
                  r"|text-to-image|image generation|video generation|diffusion transformer|adversarial|jailbreak|backdoor|small[- ]scale (?:object|benchmark)|visual autoregressive"
                  r"|hallucinat|parameter[- ]efficient|token-efficient reasoning|surveillance|crowdsourc|benchmark(?:ing)? (?:for|of) (?!effic)|person re-|retrieval|swarm|mobile (?:gui|app|agent|robots?|user)|gui agent|app control|re-?identification|fine-?tuning (?:of )?clip|prompt (?:learning|tuning)|prompt distillation|quantized prompt|federated|defen[sc]e|malicious|chatbot|(?:vision-language|efficient) (?:fine-?)?tuning|rollouts?\b|policy optimization|reinforcement learning|medical|clinical|brain|\beeg\b|sample[- ]efficient|(?<!fast, )data[- ]efficient|label[- ]efficient|annotation")

TOPICS = [
    ("image-pruning", "pruning", "Image token pruning", "Which visual tokens can a multimodal model do without?"),
    ("video-pruning", "pruning", "Video and streaming", "Removing redundancy across frames, long videos and live streams."),
    ("vla-pruning", "pruning", "Pruning for robot policies", "Dropping, caching and reusing tokens under closed-loop control."),
    ("token-compression", "pruning", "Learned compression and connectors", "Projectors, query tokens and nested budgets that emit fewer tokens by design."),
    ("compact-vlm", "compact", "Compact vision-language models", "Small backbones and fast encoders, designed to be small from the start."),
    ("compact-vla", "compact", "Compact and efficient VLAs", "Vision-language-action models sized for real-time control."),
    ("distill-quant", "compact", "Distillation, quantization and acceleration", "Making a model smaller or cheaper during or after training."),
]


def classify(paper):
    """Topic id for a paper, or None when it is out of scope."""
    title, abstract = paper["title"], paper["abstract"]
    text = title + ". " + abstract
    if not MODEL_RX.search(text):
        return None
    in_title = bool(MODEL_RX.search(title))
    is_vla = bool(VLA_RX.search(title)) or (len(VLA_RX.findall(abstract)) >= 3 and not rx(r"\bM?LLMs?\b|VLMs?\b|language models?").search(title)
                                               and rx(r"robot|manipulation|driving").search(abstract) is not None)
    hits = len(TOKEN_RX.findall(abstract))
    explicit = bool(TOKEN_RX.search(title) or REDUNDANCY_TITLE_RX.search(title))
    if explicit or not OFF_TOPIC_RX.search(title):
        if explicit or (TOKEN_TITLE_RX.search(title) and hits >= 1 and (in_title or hits >= 2)) or (in_title and hits >= 3):
            if is_vla:
                return "vla-pruning"
            if VIDEO_RX.search(title) or (len(VIDEO_RX.findall(abstract)) >= 4 and not rx(r"\bimages?\b").search(abstract)):
                return "video-pruning"
            if CONNECTOR_RX.search(title) or CONNECTOR_ABS_RX.search(abstract):
                return "token-compression"
            return "image-pruning"
    if OFF_TOPIC_RX.search(title) or not in_title:
        return None
    if USED_AS_TOOL_RX.search(title) or MODEL_FOR_RX.search(title) or not SIZE_ABS_RX.search(abstract):
        return None
    vlm, squeeze = ("compact-vla", "compact-vla") if is_vla else ("compact-vlm", "distill-quant")
    if COMPRESS_TITLE_RX.search(title):
        return squeeze
    if DISTILL_RX.search(title) and SMALL_STUDENT_RX.search(abstract):
        return squeeze
    if SMALL_MODEL_RX.search(title) or RUN_RX.search(title) or (ARCH_RX.search(title) and rx(r"efficien|fewer|cost|parameters").search(abstract)):
        return vlm
    return None


# ---------------------------------------------------------------- survey views
# Keyword evidence for the survey's own categories. A paper gets a label only when its title or
# abstract says so explicitly; otherwise it stays unplaced in that view. Names must match the LaTeX.
LABEL_RULES = {
    "Pruning Stage": [
        ("Multi-stage", r"multi-?stage|two-?stage (?:token|visual|prun|framework)|both (?:the )?(?:vision|visual) encod\w+ and"),
        ("Pre-encoder", r"(?:before|prior to) (?:the )?(?:vision|visual|image) encod|pre-?encoder"),
        ("Projector / Pre-LLM", r"pre-?llm|(?:before|prior to) (?:\w+ ){0,3}(?:the )?(?:llm|language model)"),
        ("Intra-LLM", r"(?:intermediate|early|shallow|deep|decoder|middle|llm) layers?|within the (?:llm|language model)|intra-?llm|inside the (?:llm|language model)"),
        ("Vision encoder", r"\[?cls\]? (?:token|attention)|(?:within|inside|from|in) the (?:vision|visual) encoder|encoder attention"),
    ],
    "Query Conditioning": [
        ("Hybrid (agnostic + query-guided)", r"(?:query|text|instruction|prompt)-agnostic.{0,80}(?:query|text|instruction)-(?:guided|aware|relevant)"),
        ("Query-aware", r"(?:query|text|instruction|prompt|question|task)-(?:aware|guided|conditioned|driven|relevant|dependent|relevance)|relevan\w+ to the (?:query|question|instruction|text)"),
        ("Query-agnostic", r"(?:query|text|instruction|prompt|question)-(?:agnostic|independent)"),
    ],
    "Selection Objective": [
        ("Subspace / reconstruction-based", r"subspace|low-?rank|singular value|\bsvd\b|reconstruction error"),
        ("Information-theoretic", r"\bentropy\b|mutual information|information[- ](?:theor|flow|bottleneck)"),
        ("Importance--diversity hybrid", r"(?:importance|saliency|relevance).{0,40}\bdiversity|diversity.{0,40}(?:importance|saliency|relevance)"),
        ("Diversity / coverage-based", r"\bdiversity|\bcoverage|determinantal|farthest point"),
        ("Importance-based", r"importance scor|token importance|most (?:important|informative|salient) (?:visual )?tokens|\bsaliency"),
    ],
    "Reduction Operation": [
        ("Merge / compress", r"token (?:merg|aggregat|fusion)\w*|merg\w+ (?:\w+ ){0,3}tokens|token compression"),
        ("Drop", r"token (?:prun|drop|discard)\w*|(?:drop|discard|prun)\w* (?:\w+ ){0,3}tokens"),
    ],
    "Scoring Signal": [
        ("Spectral / subspace", r"spectral|singular value|\bsvd\b|subspace|frequency domain"),
        ("Information-theoretic", r"\bentropy\b|mutual information"),
        ("Learned predictor", r"learnable (?:\w+ ){0,3}(?:prun|scor|select|predict|rout)\w*|lightweight (?:predictor|router|selector|scorer|pruner)|reinforcement learning"),
        ("Attention-based", r"attention (?:scores?|weights?|maps?|sink)|cross-attention|attention-(?:based|guided)"),
        ("Feature similarity / geometry", r"cosine similarity|feature similarity|clustering|pairwise similarity|hyperbolic"),
    ],
    "Budget Allocation": [
        ("Progressive (layer-wise)", r"progressive(?:ly)? (?:\w+ ){0,3}(?:prun|drop|reduc|compress|remov)\w*|layer-?wise prun"),
        ("Adaptive (input-dependent)", r"adaptive(?:ly)? (?:\w+ ){0,3}(?:budget|ratio|prun|number|allocat|token)\w*|dynamic(?:ally)? (?:\w+ ){0,2}(?:budget|ratio|allocat|prun|determin)\w*|variable[- ]length"),
    ],
    "Input Scope": [
        ("Video / streaming", r"video"),
        ("Multi-image", r"multi-?image"),
        ("High-resolution / text-rich", r"high-?resolution|text-?rich|\bocr\b|document understanding"),
    ],
    "Component (where)": [
        ("Numerical precision", r"quanti[sz]|\b[1-4]-bit|binary weights"),
        ("Vision encoder", r"(?:efficient|hybrid|new|fast|lightweight|compact) (?:vision|visual) (?:encoder|backbone)|encoder-free"),
        ("Connector and visual token budget", r"projector|connector|fewer visual tokens|token compression"),
        ("Action head (VLA only)", r"action (?:head|expert|decoder|tokeni[sz])|flow[- ]matching|parallel decoding"),
        ("Language backbone", r"small language model|mixture[- ]of[- ]experts|\bmoe\b|\bmamba\b|state[- ]space|layer[- ]skipping|early[- ]exit"),
    ],
    "Lifecycle (when)": [
        ("Training-time (distillation, QAT, learned pruning)", r"distill|quantization[- ]aware"),
        ("Post-training (training-free)", r"training-free|post-training quant|without (?:re-?training|additional training|fine-?tuning)|plug-and-play"),
        ("Design-time (native or assembled)", r"family of (?:\w+ ){0,3}models|from scratch|we (?:release|introduce|present) (?:\w+[- ]){0,4}(?:compact|small|tiny|lightweight)"),
    ],
    "VLA Coupling and Execution": [
        ("Dual-system (slow VLM, fast policy)", r"dual-?system|system[- ][12]\b|fast-?(?:and-?)?slow|hierarchical"),
        ("Execution-time acceleration", r"asynchronous|action reuse|parallel decoding|speculative|real-time chunking"),
        ("VLM backbone + action expert", r"action expert|diffusion (?:policy|head|expert)|flow[- ]matching"),
    ],
}
FAMILY_VIEWS = {
    "pruning": ["Pruning Stage", "Query Conditioning", "Selection Objective", "Reduction Operation",
                "Scoring Signal", "Budget Allocation", "Input Scope"],
    "compact": ["Component (where)", "Lifecycle (when)", "VLA Coupling and Execution", "Scale"],
}
FAMILY = {topic[0]: topic[1] for topic in TOPICS}


def label(paper, topic):
    """First matching category in each view that applies to the topic."""
    text = paper["title"] + ". " + paper["abstract"]
    labels = {}
    for view in FAMILY_VIEWS[FAMILY[topic]]:
        if view == "VLA Coupling and Execution" and topic != "compact-vla":
            continue
        if view == "Input Scope" and topic == "video-pruning":
            labels[view] = ["Video / streaming"]
            continue
        scope = paper["title"] if view == "Input Scope" else text
        for category, pattern in LABEL_RULES.get(view, []):
            if rx(pattern).search(scope):
                labels[view] = [category]
                break
    return labels
