using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using Mono.Cecil;
using Mono.Cecil.Cil;
using Mono.Cecil.Rocks;
static class Program {
 const string Expected="F2C33801DB6E661BAF2F48DE87A66550435514518E3CC750CC0D605E42DB1B38";
 static string Hash(string p)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p)));
 static MethodDefinition Method(ModuleDefinition m,string type,string name)=>m.Types.Single(t=>t.Name==type).Methods.Single(x=>x.Name==name);
 static void Must(bool b,string s){if(!b)throw new InvalidOperationException(s);}
 static int Main(string[] a) {
  if(a.Length!=3)throw new ArgumentException("Usage: PatchTool ORIGINAL.dll HLMZh.Runtime.dll STAGED.dll");
  string src=Path.GetFullPath(a[0]),helper=Path.GetFullPath(a[1]),dest=Path.GetFullPath(a[2]);
  Must(src!=dest&&helper!=dest,"Output must be separate");
  Must(Hash(src)==Expected,"Unexpected original assembly SHA256");
  using var original=AssemblyDefinition.ReadAssembly(src);
  using var runtime=AssemblyDefinition.ReadAssembly(helper);
  var mod=original.MainModule;var hm=runtime.MainModule;var rt=hm.Types.Single(t=>t.FullName=="HLMZh.Runtime");
  var touched=new Dictionary<string,int>();
  MethodReference Ref(string name)=>mod.ImportReference(rt.Methods.Single(x=>x.Name==name));
  void Tail(string type,string name,string hook,bool? restart=null){
   var m=Method(mod,type,name);m.Body.SimplifyMacros();var il=m.Body.GetILProcessor();var rets=m.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray();
   Must(rets.Length>0&&m.ReturnType.FullName=="System.Void",$"Unexpected target {m.FullName}");
   foreach(var ret in rets){
    // Existing branches target same instruction, now the start of the hook.
    ret.OpCode=OpCodes.Ldarg_0;ret.Operand=null;
    Instruction p=ret;
    if(restart.HasValue){var b=Instruction.Create(restart.Value?OpCodes.Ldc_I4_1:OpCodes.Ldc_I4_0);il.InsertAfter(p,b);p=b;}
    var c=Instruction.Create(OpCodes.Call,Ref(hook));il.InsertAfter(p,c);il.InsertAfter(c,Instruction.Create(OpCodes.Ret));
   }
   touched[m.FullName]=rets.Length;
  }
  void Guard(string type,string name,string hook,bool skipWhenTrue){
   var m=Method(mod,type,name);m.Body.SimplifyMacros();var il=m.Body.GetILProcessor();var first=m.Body.Instructions[0];
   var code=new[]{Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Call,Ref(hook)),Instruction.Create(skipWhenTrue?OpCodes.Brfalse:OpCodes.Brtrue,first),Instruction.Create(OpCodes.Ret)};
   foreach(var i in code)il.InsertBefore(first,i);
   touched[m.FullName]=1;
  }
  var options=mod.Types.Single(x=>x.Name=="OPTIONS");Must(!options.Methods.Any(x=>x.Name=="OnGUI"),"OnGUI already exists");
  var gui=new MethodDefinition("OnGUI",MethodAttributes.Private|MethodAttributes.HideBySig,mod.TypeSystem.Void);
  options.Methods.Add(gui);var g=gui.Body.GetILProcessor();g.Emit(OpCodes.Ldarg_0);g.Emit(OpCodes.Call,Ref("LanguageGUI"));g.Emit(OpCodes.Ret);touched[gui.FullName]=1;
  Tail("SceneManager","Awake","ConfigureScene");
  Tail("Message","ProcessEvent","MessageFont",false);
  Tail("Message","Restart","MessageFont",true);
  Tail("Log","ProcessEvent","LogFont");
  foreach(var t in new[]{"DeleteSaveRussianTranslation","MenuRussianTranslation","SaveRussianTranslation"})Tail(t,"Start","UI");
  Tail("RussianTranslationHelper","Awake","UI");
  Tail("Load","OnEnable","LoadLabel");
  Guard("Translator","Awake","LoadChineseTranslation",true);
  Guard("Translator","Start","CanTranslate",false);
  original.Write(dest,new WriterParameters{WriteSymbols=false});
  using var before=AssemblyDefinition.ReadAssembly(src);using var after=AssemblyDefinition.ReadAssembly(dest);
  var typesBefore=Flatten(before.MainModule.Types).ToDictionary(x=>x.FullName);var typesAfter=Flatten(after.MainModule.Types).ToDictionary(x=>x.FullName);
  Must(typesBefore.Keys.OrderBy(x=>x).SequenceEqual(typesAfter.Keys.OrderBy(x=>x)),"Type set changed");
  int unchanged=0,verified=0;
  foreach(var kv in typesBefore){
   var t=kv.Value;var n=typesAfter[kv.Key];
   Must(t.Fields.Select(f=>f.FullName).SequenceEqual(n.Fields.Select(f=>f.FullName)),"Fields changed "+t.FullName);
   var originalMethods=t.Methods.ToDictionary(m=>m.FullName);var newMethods=n.Methods.ToDictionary(m=>m.FullName);
   foreach(var m in originalMethods.Values){
    var other=newMethods[m.FullName];
    Must(m.HasBody==other.HasBody,"Body presence mismatch");
    if(!m.HasBody)continue;
    if(touched.TryGetValue(m.FullName,out var count)){
     int calls=other.Body.Instructions.Count(i=>i.OpCode==OpCodes.Call&&i.Operand is MethodReference r&&r.DeclaringType.FullName=="HLMZh.Runtime");
     Must(calls==count,"Injected call count mismatch "+m.FullName);
     Must(m.Body.ExceptionHandlers.Count==other.Body.ExceptionHandlers.Count,"Exception handlers changed "+m.FullName);
     verified++;
    }else{
     Must(Normalized(m)==Normalized(other),"Non-target method changed "+m.FullName);unchanged++;
    }
   }
  }
  Must(after.MainModule.AssemblyReferences.Count(r=>r.Name=="HLMZh.Runtime")==1,"Helper reference missing");
  Must(verified==touched.Count-1,"Target verification count mismatch");
  Console.WriteLine($"Original: {Hash(src)}\nStaged: {Hash(dest)}\nHooked methods: {verified}, new OnGUI: 1, unchanged IL bodies: {unchanged}");
  foreach(var e in touched)Console.WriteLine($"{e.Key} -> {e.Value} calls");
  return 0;
 }
 static IEnumerable<TypeDefinition> Flatten(IEnumerable<TypeDefinition> roots){foreach(var t in roots){yield return t;foreach(var c in Flatten(t.NestedTypes))yield return c;}}
 static string Normalized(MethodDefinition m){
  var b=m.Body;var ins=b.Instructions;
  string Op(object? o)=>o switch{null=>"",Instruction i=>"#"+ins.IndexOf(i),Instruction[] a=>string.Join(",",a.Select(i=>ins.IndexOf(i))),VariableDefinition v=>"v"+v.Index,ParameterDefinition p=>"p"+p.Index,MemberReference r=>r.FullName,CallSite c=>c.FullName,_=>Convert.ToString(o,System.Globalization.CultureInfo.InvariantCulture)??""};
  string Eh(ExceptionHandler h)=>string.Join(":",h.HandlerType,Op(h.TryStart),Op(h.TryEnd),Op(h.HandlerStart),Op(h.HandlerEnd),Op(h.FilterStart),Op(h.CatchType));
  return string.Join("\n",ins.Select(i=>i.OpCode.Code+":"+Op(i.Operand)))+"\n"+string.Join("\n",b.ExceptionHandlers.Select(Eh))+"\n"+string.Join(",",b.Variables.Select(v=>v.VariableType.FullName));
 }
}
