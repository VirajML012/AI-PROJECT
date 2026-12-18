let model
self.onmessage=async({data:{audio,lang}})=>{
try{
 const {pipeline,env}=await import('https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.7.2')
 env.allowLocalModels=false
 env.backends.onnx.wasm.numThreads=1
 model??=await pipeline('automatic-speech-recognition','onnx-community/whisper-base',{dtype:'q8',device:'wasm'})
 const r=await model(audio,{language:lang,task:'transcribe',chunk_length_s:25,stride_length_s:3})
 let english=''
 if(lang!=='en'&&r.text?.trim()){
   try{english=(await model(audio,{language:lang,task:'translate',chunk_length_s:25,stride_length_s:3})).text}catch{}
 }
 postMessage({text:r.text,english})
}catch{postMessage({error:true})}
}
