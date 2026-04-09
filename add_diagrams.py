"""Add UML diagram slides to the existing AI Professor PPT."""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

BG = RGBColor(0x0A,0x0A,0x0F)
SURF = RGBColor(0x12,0x12,0x1A)
SURF2 = RGBColor(0x1A,0x1A,0x2E)
PRI = RGBColor(0x6C,0x63,0xFF)
PRIL = RGBColor(0x8B,0x83,0xFF)
SEC = RGBColor(0x00,0xD9,0xFF)
W = RGBColor(0xF0,0xF0,0xF5)
G = RGBColor(0x88,0x88,0xAA)
M = RGBColor(0x55,0x55,0x70)
OK = RGBColor(0x00,0xE6,0x76)
WARN = RGBColor(0xFF,0xB7,0x4D)
ERR = RGBColor(0xFF,0x52,0x52)
ACC = RGBColor(0xA7,0x8B,0xFA)
VIO = RGBColor(0x8B,0x5C,0xF6)
EMR = RGBColor(0x10,0xB9,0x81)
AMB = RGBColor(0xF5,0x9E,0x0B)
ROSE = RGBColor(0xF4,0x3F,0x5E)
WHITE = RGBColor(0xFF,0xFF,0xFF)

def bg(s): f=s.background.fill; f.solid(); f.fore_color.rgb=BG
def txt(s,l,t,w,h,tx,sz=14,c=W,b=False,a=PP_ALIGN.LEFT):
    tb=s.shapes.add_textbox(Inches(l),Inches(t),Inches(w),Inches(h))
    p=tb.text_frame.paragraphs[0]; tb.text_frame.word_wrap=True
    p.text=tx; p.font.size=Pt(sz); p.font.color.rgb=c; p.font.bold=b; p.font.name="Calibri"; p.alignment=a
    return tb
def box(s,l,t,w,h,c=SURF2):
    sh=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,Inches(l),Inches(t),Inches(w),Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb=c; sh.line.fill.background(); sh.adjustments[0]=0.05
    return sh
def arrow(s,l,t,w,h,c=PRIL):
    sh=s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW,Inches(l),Inches(t),Inches(w),Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb=c; sh.line.fill.background()
def circle(s,l,t,sz,c):
    sh=s.shapes.add_shape(MSO_SHAPE.OVAL,Inches(l),Inches(t),Inches(sz),Inches(sz))
    sh.fill.solid(); sh.fill.fore_color.rgb=c; sh.line.fill.background()
def title(s,t):
    txt(s,0.5,0.3,12,0.6,t,32,WHITE,True)
    box(s,0.5,0.85,4,0.04,PRI)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

# ── SLIDE: Datasets & Preprocessing ──
sl=prs.slides.add_slide(prs.slide_layouts[6]); bg(sl)
title(sl,"Datasets & Data Preprocessing")
txt(sl,0.5,1.1,12,0.3,"4 Data Sources → 354,244 Training Examples",16,SEC,True)
# Table header
box(sl,0.5,1.5,12.3,0.4,SURF)
for x,t in [(0.7,"SOURCE"),(3.2,"EXAMPLES"),(4.7,"SHARE"),(5.8,"PREPROCESSING STEPS")]:
    txt(sl,x,1.55,2,0.3,t,9,M,True)
ds=[("Education Dialogue","347,854","98.2%","Download from HuggingFace → Extract instruction/output → Filter <100 chars → Tag source"),
    ("OpenStax Textbooks","4,771","1.3%","Fetch via API → Parse HTML → Clean text → Chunk to 1024 tokens → Convert to Q&A JSONL"),
    ("arXiv Papers","1,489","0.4%","Query API (cs.AI, cs.LG, math) → Extract abstracts → Strip LaTeX → Convert to Q&A JSONL"),
    ("Wikipedia","130","0.04%","Fetch 15 categories via API → Remove citations → Chunk to 1024 tokens → Convert to Q&A JSONL")]
for i,(n,c2,p,d) in enumerate(ds):
    y=2.0+i*0.55; box(sl,0.5,y,12.3,0.45,SURF2 if i%2==0 else SURF)
    txt(sl,0.7,y+0.05,2.3,0.3,n,11,WHITE,True); txt(sl,3.2,y+0.05,1.2,0.3,c2,11,G)
    txt(sl,4.7,y+0.05,0.8,0.3,p,11,PRIL,True); txt(sl,5.8,y+0.05,7,0.3,d,9,G)
# Pipeline flow
txt(sl,0.5,4.3,12,0.3,"Preprocessing Pipeline",16,ACC,True)
steps=["Download\nRaw Data","Clean Text\nRemove HTML/LaTeX","Chunk Text\nMax 1024 tokens","Convert to\nJSONL Format","Train/Val Split\n90% / 10%"]
for i,s in enumerate(steps):
    x=0.5+i*2.5; box(sl,x,4.7,2.0,0.9,SURF2); txt(sl,x+0.1,4.75,1.8,0.8,s,10,W,False,PP_ALIGN.CENTER)
    if i<4: arrow(sl,x+2.05,5.0,0.35,0.25,PRIL)
# Output
box(sl,0.5,5.9,5.8,0.7,SURF)
txt(sl,0.7,5.95,5.5,0.3,"Output Format: Instruction-Tuning JSONL",12,OK,True)
txt(sl,0.7,6.25,5.5,0.3,'Fields: instruction, input, output, source, metadata  |  Split: 318,819 train + 35,425 val',9,M)
box(sl,6.8,5.9,6,0.7,SURF)
txt(sl,7.0,5.95,5.5,0.3,"Token Stats",12,WARN,True)
txt(sl,7.0,6.25,5.5,0.3,"~27.8M output tokens  |  Max seq length: 2,048  |  Tokenizer: tiktoken",9,M)

# ── SLIDE: Use Case Diagram ──
sl=prs.slides.add_slide(prs.slide_layouts[6]); bg(sl)
title(sl,"Use Case Diagram")
# System boundary
box(sl,3,1.2,7.5,5.8,SURF)
txt(sl,3.2,1.3,7,0.3,"AI Professor Platform",14,SEC,True)
# Actors
box(sl,0.3,2.0,2.2,1.0,SURF2); txt(sl,0.3,2.05,2.2,0.3,"👨‍🎓 Student",13,WHITE,True,PP_ALIGN.CENTER)
txt(sl,0.3,2.4,2.2,0.3,"Primary User",9,M,False,PP_ALIGN.CENTER)
box(sl,11,2.0,2.2,1.0,SURF2); txt(sl,11,2.05,2.2,0.3,"👨‍🏫 Faculty",13,WHITE,True,PP_ALIGN.CENTER)
txt(sl,11,2.4,2.2,0.3,"Admin / Reviewer",9,M,False,PP_ALIGN.CENTER)
# Use cases
ucs=[("UC1","Ask Academic Question",PRI,1.5),("UC2","Select Difficulty",PRIL,2.3),
     ("UC3","Listen to Audio",VIO,3.1),("UC4","Generate Quiz",AMB,3.9),
     ("UC5","Get Summary Notes",EMR,4.7),("UC6","View Visual Lesson",ROSE,5.5),
     ("UC7","Browse Sample Prompts",SEC,6.3)]
for uc,name,col,y in ucs:
    sh=sl.shapes.add_shape(MSO_SHAPE.OVAL,Inches(4.2),Inches(y),Inches(4.5),Inches(0.55))
    sh.fill.solid(); sh.fill.fore_color.rgb=col; sh.line.fill.background()
    txt(sl,4.2,y+0.08,4.5,0.35,name,11,WHITE,True,PP_ALIGN.CENTER)
# Faculty-only use cases
facs=[("UC8","View Project Info",G,1.5),("UC9","Check System Health",G,2.3)]
for uc,name,col,y in facs:
    sh=sl.shapes.add_shape(MSO_SHAPE.OVAL,Inches(4.2),Inches(y),Inches(4.5),Inches(0.55))
    sh.fill.solid(); sh.fill.fore_color.rgb=SURF2; sh.line.color.rgb=col
    txt(sl,4.2,y+0.08,4.5,0.35,name,11,G,False,PP_ALIGN.CENTER)
# Arrows from student
for y in [1.5,2.3,3.1,3.9,4.7,5.5,6.3]: arrow(sl,2.55,y+0.15,1.55,0.2,RGBColor(0x44,0x44,0x66))
# Arrows from faculty
for y in [1.5,2.3]: arrow(sl,8.8,y+0.15,2.1,0.2,RGBColor(0x44,0x44,0x66))
# Legend
txt(sl,0.3,6.5,2.5,0.3,"«includes» UC1 → UC2",9,M)
txt(sl,0.3,6.8,2.5,0.3,"«extends» UC1 → UC3-UC6",9,M)

# ── SLIDE: Class Diagram ──
sl=prs.slides.add_slide(prs.slide_layouts[6]); bg(sl)
title(sl,"Class Diagram")
classes=[
 (0.3,1.2,3.3,2.8,"FastAPIApp",OK,["+lifespan(app)","+health_check(): HealthResponse","+chat_endpoint(req): StreamingResponse","+quiz_endpoint(req): StreamingResponse","+summary_endpoint(req): StreamingResponse","+audio_endpoint(req): AudioResponse","+video_plan_endpoint(req): StreamingResponse"]),
 (0.3,4.3,3.3,1.8,"Settings",WARN,["+BASE_MODEL: str","+ADAPTER_DIR: str","+TEMPERATURE: float","+MAX_NEW_TOKENS: int","+HOST: str, PORT: int"]),
 (4.0,1.2,3.3,2.4,"ModelEngine",ACC,["−_model: AutoModelForCausalLM","−_tokenizer: AutoTokenizer","−_device: str","+load_model()","+get_status(): dict","+generate_stream(): Generator","+generate_sync(): tuple"]),
 (7.7,1.2,2.6,1.6,"ChatRequest",PRIL,["+messages: list[MessageItem]","+temperature: float","+difficulty: str","+stream: bool"]),
 (10.5,1.2,2.6,1.2,"QuizRequest",AMB,["+topic: str","+difficulty: str","+num_questions: int"]),
 (7.7,3.1,2.6,1.2,"SummaryRequest",EMR,["+text: str","+style: str"]),
 (10.5,2.6,2.6,1.4,"AudioRequest",VIO,["+text: str","+voice: str","+speed: float"]),
 (7.7,4.6,2.6,1.4,"VideoPlanRequest",ROSE,["+topic: str","+explanation: str","+num_scenes: int"]),
 (10.5,4.2,2.6,1.4,"AudioResponse",VIO,["+engine: str","+text: str","+audio_url: str?"]),
 (4.0,4.0,3.3,1.2,"HealthResponse",OK,["+status: str","+model_loaded: bool","+device: str"]),
]
for x,y,w,h,name,col,attrs in classes:
    box(sl,x,y,w,h,SURF)
    # Header
    box(sl,x,y,w,0.35,col)
    txt(sl,x+0.1,y+0.03,w-0.2,0.3,name,11,WHITE,True,PP_ALIGN.CENTER)
    for i,a in enumerate(attrs):
        txt(sl,x+0.1,y+0.4+i*0.22,w-0.2,0.2,a,8,G)
# Relationships
txt(sl,3.5,3.7,0.5,0.3,"→",18,M,False,PP_ALIGN.CENTER)
txt(sl,3.5,5.0,0.5,0.3,"→",18,M,False,PP_ALIGN.CENTER)
txt(sl,7.3,2.0,0.5,0.3,"→",18,M,False,PP_ALIGN.CENTER)

# ── SLIDE: Sequence Diagram ──
sl=prs.slides.add_slide(prs.slide_layouts[6]); bg(sl)
title(sl,"Sequence Diagram — Chat Flow")
# Lifelines
actors=[("Student",0.5,PRI),("Frontend",3.0,SEC),("Backend",5.5,OK),("Model",8.0,ACC),("TTS",10.5,VIO)]
for name,x,col in actors:
    box(sl,x,1.1,2.0,0.45,col); txt(sl,x,1.15,2.0,0.35,name,11,WHITE,True,PP_ALIGN.CENTER)
    box(sl,x+0.95,1.55,0.1,5.5,RGBColor(0x33,0x33,0x44))
# Messages
msgs=[
 (1.1,"Types question",0.5,3.0,WHITE),
 (1.5,"POST /chat {messages, difficulty}",3.0,5.5,SEC),
 (1.9,"Build prompt + tokenize",5.5,8.0,OK),
 (2.3,"Stream tokens (real-time)",8.0,5.5,ACC),
 (2.7,"Stream chunks → render",5.5,3.0,OK),
 (3.1,"Display answer progressively",3.0,0.5,SEC),
 (3.6,"Clicks 'Listen'",0.5,3.0,VIO),
 (3.9,"POST /audio {text}",3.0,5.5,VIO),
 (4.2,"{engine: browser-tts, text}",5.5,3.0,VIO),
 (4.5,"speechSynthesis.speak()",3.0,10.5,VIO),
 (4.9,"Clicks 'Quiz Me'",0.5,3.0,AMB),
 (5.2,"POST /quiz {topic}",3.0,5.5,AMB),
 (5.5,"Stream MCQ cards",5.5,3.0,AMB),
 (5.8,"Clicks 'Summarize'",0.5,3.0,EMR),
 (6.1,"POST /summary {text}",3.0,5.5,EMR),
 (6.4,"Stream revision notes",5.5,3.0,EMR),
]
for y,label,x1,x2,col in msgs:
    lx=min(x1,x2)+1.0; w2=abs(x2-x1)-0.9
    if x2>x1:
        arrow(sl,x1+1.1,y,w2,0.15,col)
    else:
        sh=sl.shapes.add_shape(MSO_SHAPE.LEFT_ARROW,Inches(x2+1.1),Inches(y),Inches(w2),Inches(0.15))
        sh.fill.solid(); sh.fill.fore_color.rgb=col; sh.line.fill.background()
    txt(sl,lx+0.1,y-0.2,w2,0.2,label,7,col)

# ── SLIDE: Activity Diagram ──
sl=prs.slides.add_slide(prs.slide_layouts[6]); bg(sl)
title(sl,"Activity Diagram — User Learning Flow")
# Flow nodes
nodes=[
 (5.5,1.1,2.5,0.45,"🎓 Open App",PRI),
 (5.5,1.8,2.5,0.45,"View Landing Page",SURF2),
 (5.5,2.5,2.5,0.45,"Go to Chat Page",SEC),
 (5.5,3.2,2.5,0.45,"Select Difficulty",WARN),
 (5.5,3.9,2.5,0.45,"Type Question & Send",PRI),
 (5.5,4.6,2.5,0.45,"Receive Streamed Answer",SEC),
]
for x,y,w,h,label,col in nodes:
    sh=sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb=col; sh.line.fill.background(); sh.adjustments[0]=0.15
    txt(sl,x,y+0.05,w,0.35,label,11,WHITE,True,PP_ALIGN.CENTER)
# Arrows between nodes
for y in [1.55,2.25,2.95,3.65,4.35]:
    arrow(sl,6.6,y,0.3,0.15,RGBColor(0x55,0x55,0x70))
# Decision diamond after answer
sh=sl.shapes.add_shape(MSO_SHAPE.DIAMOND,Inches(5.5),Inches(5.3),Inches(2.5),Inches(0.6))
sh.fill.solid(); sh.fill.fore_color.rgb=SURF2; sh.line.color.rgb=PRIL
txt(sl,5.5,5.35,2.5,0.4,"Choose Action",10,PRIL,True,PP_ALIGN.CENTER)
arrow(sl,6.6,5.05,0.3,0.15,RGBColor(0x55,0x55,0x70))
# Action branches
actions=[(1.0,6.2,"🔊 Listen\nAudio TTS",VIO),(4.0,6.2,"📝 Summarize\nRevision Notes",EMR),
         (7.0,6.2,"❓ Quiz Me\nMCQ Cards",AMB),(10.0,6.2,"🎬 Visual Lesson\nStoryboard",ROSE)]
for x,y,label,col in actions:
    sh=sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,Inches(x),Inches(y),Inches(2.5),Inches(0.7))
    sh.fill.solid(); sh.fill.fore_color.rgb=col; sh.line.fill.background(); sh.adjustments[0]=0.12
    txt(sl,x,y+0.08,2.5,0.55,label,10,WHITE,True,PP_ALIGN.CENTER)
# Branch arrows
for x in [1.0,4.0,7.0,10.0]:
    sh=sl.shapes.add_shape(MSO_SHAPE.DOWN_ARROW,Inches(x+1.1),Inches(5.9),Inches(0.3),Inches(0.25))
    sh.fill.solid(); sh.fill.fore_color.rgb=RGBColor(0x55,0x55,0x70); sh.line.fill.background()
# Loop back
txt(sl,0.3,5.4,1.0,0.3,"↺ Ask\nAnother",9,G,False,PP_ALIGN.CENTER)
arrow(sl,0.3,5.15,1.0,0.2,RGBColor(0x44,0x44,0x66))

# ── SLIDE: System Architecture (Detailed) ──
sl=prs.slides.add_slide(prs.slide_layouts[6]); bg(sl)
title(sl,"System Architecture (Detailed)")
# Client layer
box(sl,0.3,1.2,4.0,2.8,SURF); txt(sl,0.5,1.3,3.5,0.3,"🌐  CLIENT LAYER",14,SEC,True)
comps=[("Next.js 16 Frontend","React 19 + Tailwind v4"),("Web Speech API","Browser-side TTS"),("State Manager","React useState/useRef")]
for i,(n,d) in enumerate(comps):
    y=1.7+i*0.65; box(sl,0.5,y,3.6,0.5,SURF2)
    txt(sl,0.65,y+0.03,2.5,0.2,n,10,WHITE,True); txt(sl,0.65,y+0.25,3.3,0.2,d,8,M)
# API layer
box(sl,4.8,1.2,4.0,4.5,SURF); txt(sl,5.0,1.3,3.5,0.3,"⚡  API LAYER",14,OK,True)
txt(sl,5.0,1.7,3.5,0.2,"FastAPI + Uvicorn + CORS",9,M)
eps=[("GET","/health","Status check",OK),("POST","/chat","Streaming explain",PRIL),
     ("POST","/quiz","MCQ generation",AMB),("POST","/summary","Revision notes",EMR),
     ("POST","/audio","TTS payload",VIO),("POST","/video-plan","Storyboard",ROSE)]
for i,(mt,p,d,c) in enumerate(eps):
    y=2.0+i*0.55; box(sl,5.0,y,3.6,0.45,SURF2)
    txt(sl,5.1,y+0.05,0.5,0.2,mt,8,c,True); txt(sl,5.7,y+0.05,1.0,0.2,p,9,WHITE,True)
    txt(sl,6.8,y+0.05,1.7,0.2,d,8,M)
# Model layer
box(sl,9.3,1.2,3.7,2.8,SURF); txt(sl,9.5,1.3,3.3,0.3,"🧠  MODEL LAYER",14,ACC,True)
ml=[("Base Model","Qwen2.5-0.5B-Instruct"),("QLoRA Adapter","67M params, r=32"),
    ("Tokenizer","Chat template"),("Inference","TextIteratorStreamer")]
for i,(n,d) in enumerate(ml):
    y=1.7+i*0.65; box(sl,9.5,y,3.3,0.5,SURF2)
    txt(sl,9.65,y+0.03,2.2,0.2,n,10,WHITE,True); txt(sl,9.65,y+0.25,3.0,0.2,d,8,M)
# Data layer
box(sl,9.3,4.3,3.7,1.4,SURF); txt(sl,9.5,4.4,3.3,0.3,"📊  DATA LAYER",14,WARN,True)
txt(sl,9.5,4.8,3.3,0.2,"354,244 training examples",10,WHITE,True)
txt(sl,9.5,5.05,3.3,0.2,"4 sources | JSONL format",9,M)
txt(sl,9.5,5.3,3.3,0.2,"train.jsonl + val.jsonl",9,M)
# Arrows between layers
arrow(sl,4.35,2.5,0.35,0.25,SEC); arrow(sl,8.85,2.5,0.35,0.25,OK)
txt(sl,4.35,2.2,0.5,0.3,"HTTP",8,M,False,PP_ALIGN.CENTER)
txt(sl,8.85,2.2,0.5,0.3,"Inference",8,M,False,PP_ALIGN.CENTER)

# Save
out=r"c:\Users\gandi\OneDrive\Desktop\Ai professor\AI_Professor_Presentation.pptx"
prs.save(out)
print(f"✅ Saved {len(prs.slides)} slides to {out}")

if __name__=="__main__":
    from add_diagrams import *
