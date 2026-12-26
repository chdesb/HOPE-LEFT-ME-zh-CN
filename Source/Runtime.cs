using System;
using System.IO;
using System.Reflection;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using TMPro;
namespace HLMZh {
 public static class Runtime {
  static Font dialogue,narration,ui;
  static TMP_FontAsset tmp,logTmp,logOriginal,logPrimary;
  static readonly Texture2D[] languageArts=new Texture2D[4]; static bool languageArtFailed;
  static bool shownError; static bool translationReady;
  static readonly BindingFlags flags=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
  static object Field(object obj,string name) { for(Type t=obj.GetType();t!=null;t=t.BaseType){var f=t.GetField(name,flags|BindingFlags.DeclaredOnly);if(f!=null)return f.GetValue(obj);}return null; }
  static bool Chinese { get {return OPTIONS.instance!=null&&OPTIONS.instance.Language=="chinese";} }
  static bool Fonts(){if(!dialogue)dialogue=Resources.Load<Font>("hlmzh/dialogue");if(!narration)narration=Resources.Load<Font>("hlmzh/narration");if(!ui)ui=Resources.Load<Font>("hlmzh/ui");return dialogue&&narration&&ui;}
  static float CenterY(Rect viewport,float fraction){return Screen.height-viewport.yMax+viewport.height*fraction;}
  static Texture2D LanguageArt(Transform parent){
   int frame=0;
   var renderer=parent?parent.GetComponent<SpriteRenderer>():null;
   // Synchronize exactly to original animator's four hand-drawn frames.
   if(renderer&&renderer.sprite){
    switch(renderer.sprite.name){case "language1":frame=0;break;case "language2":frame=1;break;case "language3":frame=2;break;case "language4":frame=3;break;default:frame=Mathf.FloorToInt(Time.unscaledTime*12f)%4;break;}
   }
   if(languageArtFailed)return null;
   if(languageArts[frame])return languageArts[frame];
   Texture2D texture=null;
   try {
    using(var stream=typeof(Runtime).Assembly.GetManifestResourceStream("HLMZh.LanguageLabel."+frame+".png")){
     if(stream==null)throw new InvalidDataException("Missing language artwork");
     using(var bytes=new MemoryStream()){
      stream.CopyTo(bytes);texture=new Texture2D(2,2,TextureFormat.RGBA32,false);
      if(!ImageConversion.LoadImage(texture,bytes.ToArray(),true))throw new InvalidDataException("Bad language artwork");
     }
     texture.filterMode=FilterMode.Bilinear;texture.wrapMode=TextureWrapMode.Clamp;languageArts[frame]=texture;
    }
   }catch(Exception e){if(texture)UnityEngine.Object.Destroy(texture);languageArtFailed=true;Debug.LogWarning("HLM Chinese artwork fallback: "+e.Message);return null;}
   return languageArts[frame];
  }
  static float SourcePixelScale(Transform parent,float viewportUnit){
   var camera=Camera.main;var renderer=parent?parent.GetComponent<SpriteRenderer>():null;
   if(camera&&renderer&&renderer.sprite&&renderer.sprite.pixelsPerUnit>0f){
    var p=renderer.transform;
    var a=camera.WorldToScreenPoint(p.TransformPoint(Vector3.zero));
    var b=camera.WorldToScreenPoint(p.TransformPoint(Vector3.right/renderer.sprite.pixelsPerUnit));
    float pixels=Vector2.Distance(new Vector2(a.x,a.y),new Vector2(b.x,b.y));
    if(pixels>0f&&!float.IsNaN(pixels)&&!float.IsInfinity(pixels))return pixels;
   }
   return viewportUnit/300f;
  }
  public static void LanguageGUI(object owner) { if(!ReferenceEquals(owner, OPTIONS.instance))return;
   if(UnityEngine.SceneManagement.SceneManager.GetActiveScene().buildIndex!=0)return;
   // Existing language collider objects are active only on the language selection screen.
   var choices=UnityEngine.Object.FindObjectsOfType<ChangeLanguage>();ChangeLanguage english=null;
   foreach(var c in choices)if((string)Field(c,"language")=="english"){english=c;break;}
   if(!english)return;
   if(!Fonts()) {if(!shownError){Debug.LogWarning("HLM simplified Chinese font resources not loaded");shownError=true;}return;}
   var viewport=Camera.main?Camera.main.pixelRect:new Rect(0,0,Screen.width,Screen.height);
   float unit=Mathf.Min(viewport.width,viewport.height);float width=unit*.46f,height=unit*.12f;
   var rect=new Rect(viewport.x+(viewport.width-width)*.5f,CenterY(viewport,.81f)-height*.5f,width,height);
   var style=new GUIStyle(GUI.skin.label);style.font=dialogue;style.fontSize=Mathf.Max(18,Mathf.RoundToInt(viewport.height*.045f));style.alignment=TextAnchor.MiddleCenter;
   style.normal.textColor=Color.white;style.hover.textColor=new Color(.8f,.8f,.8f,1);style.active.textColor=new Color(.65f,.65f,.65f,1);
   var art=LanguageArt(english.transform.parent);
   bool clicked;
   if(art) {
    clicked=GUI.Button(rect,GUIContent.none,GUIStyle.none);
    if(UnityEngine.Event.current.type==EventType.Repaint){
     float sourcePixel=SourcePixelScale(english.transform.parent,unit);
     float aw=art.width*sourcePixel,ah=art.height*sourcePixel;
     var draw=new Rect(rect.center.x-aw*.5f,rect.center.y-ah*.5f,aw,ah);
     var color=GUI.color;
     if(rect.Contains(UnityEngine.Event.current.mousePosition))GUI.color=new Color(color.r*.85f,color.g*.85f,color.b*.85f,color.a);
     GUI.DrawTexture(draw,art,ScaleMode.ScaleToFit,true);
     GUI.color=color;
    }
   }else clicked=GUI.Button(rect,"简体中文",style);
   if(clicked) {
    try {var path=Path.Combine(Application.streamingAssetsPath,"Translations/chinese.tra");var lines=File.ReadAllLines(path);if(lines.Length!=638)throw new InvalidDataException("Expected 638 translated lines");foreach(var line in lines)if(string.IsNullOrWhiteSpace(line))throw new InvalidDataException("Empty line");}
    catch(Exception e){Debug.LogWarning("HLM Chinese translation not ready: "+e.Message);return;}
    var vhs=Field(english,"vhs") as GameObject;var disclaimer=Field(english,"fontDisclaimer") as GameObject;
    if(!vhs||!disclaimer||!english.transform.parent){Debug.LogWarning("HLM Chinese language menu references not ready");return;}
    OPTIONS.instance.Language="chinese";translationReady=true;vhs.SetActive(true);disclaimer.SetActive(false);english.transform.parent.gameObject.SetActive(false);ScanMenu(english);
   }
  }
  static void Set(Text t,string text=null,bool choice=false,bool pixel=false) {if(!t||!Fonts())return;t.font=choice||pixel?dialogue:UiFont();if(text!=null)t.text=text;if(choice){t.fontSize=52;t.resizeTextForBestFit=false;t.horizontalOverflow=HorizontalWrapMode.Wrap;}}
  static Font UiFont(){if(!ui)ui=Resources.Load<Font>("hlmzh/ui");return ui?ui:dialogue;} static TMP_FontAsset Tmp(){if(tmp)return tmp;if(!Fonts())return null;tmp=TMP_FontAsset.CreateFontAsset(UiFont());if(tmp){tmp.isMultiAtlasTexturesEnabled=true;}return tmp;}
  static void SetTmp(TMP_Text t,string text=null){if(!t)return;var f=Tmp();if(!f)return;t.font=f;if(text!=null)t.text=text;}
  public static void ConfigureScene(object obj) {
   if(!Chinese||!Fonts())return;
   var choices=Field(obj,"choiceTexts") as Text[];if(choices!=null)foreach(var t in choices)Set(t,null,true);
   // Original name banner/Latin input typography deliberately retained. UI helper labels localized separately.
   var scene=(Component)obj;
   foreach(var t in Resources.FindObjectsOfTypeAll<Text>()) {
    if(!t.gameObject.scene.IsValid()||t.gameObject.scene!=scene.gameObject.scene)continue;
    if(t.transform.parent&&t.transform.parent.name=="Rewind")Set(t,"回溯！！！",false,true);
   }
  }
  public static void MessageFont(object obj,bool restoreText){
   if(!Chinese||!Fonts())return;
   var s=SceneManager.Instance;if(!s)return;
   var t=s.MessageText;var m=(Message)obj;
   t.font=string.IsNullOrEmpty(m.SpeakerName)?narration:dialogue;
   // Stable sizing throughout the existing typewriter animation; keep native line wrapping.
   t.fontSize=64;t.resizeTextForBestFit=false;t.horizontalOverflow=HorizontalWrapMode.Wrap;
   if(restoreText)t.text=m.MessageProperty;
  }
  public static void LogFont(object ignored) {
   if(!Chinese||!Fonts())return;
   var s=SceneManager.Instance;if(!s||!s.Log)return;
   var t=s.Log.GetComponent<TMP_Text>();if(!t||!t.font)return;
   // The original VCR SDF asset holds the exact digit metrics and mark geometry.
   // Clone only this log font; append Chinese fallback without modifying the shared original.
   if(!logTmp){
    logTmp=TMP_FontAsset.CreateFontAsset(narration);
    if(logTmp){
     logTmp.isMultiAtlasTexturesEnabled=true;
     if(!logTmp.TryAddCharacters("\u5c0f\u65f6\u540e"))Debug.LogWarning("HLM Chinese log fallback did not preload all glyphs");
    }
   }
   if(!logTmp)return;
   if(!logPrimary||(t.font!=logPrimary&&t.font!=logOriginal)){
    logOriginal=t.font;
    logPrimary=UnityEngine.Object.Instantiate(logOriginal);
    logPrimary.name="HLMZh Log (original numerals)";
    var fallbacks=new List<TMP_FontAsset>{logTmp};
    if(logOriginal.fallbackFontAssetTable!=null)fallbacks.AddRange(logOriginal.fallbackFontAssetTable);
    logPrimary.fallbackFontAssetTable=fallbacks;
   }
   t.font=logPrimary;
   t.ForceMeshUpdate(true,true);
  }
  static void ConfirmButton(Text t,string label) {
   if(!t)return;
   Set(t,label);
   // Original stretched child occupies a 75x30 button; Noto's line height
   // at the original 24px is 34.75px and Truncate omits the entire line.
   t.fontSize=20;t.resizeTextForBestFit=false;
   t.verticalOverflow=VerticalWrapMode.Overflow;
   t.alignment=TextAnchor.MiddleCenter;
  }
  static void PauseButton(Text t,string label) {
   if(!t)return;
   Set(t,label);
   // Both original pause buttons use (2,4) parent scale and (.25,.25) label scale.
   // Compensate only these translated child labels to world scale (.70,.70).
   var tr=t.rectTransform;
   var scale=tr.localScale;
   tr.localScale=new Vector3(.35f,.175f,scale.z);
  }
  static void MusicLabels(TMP_Text music) {
   if(!music)return;
   var parent=music.transform.parent;
   if(!parent){SetTmp(music,"（视觉小说版）                         （专辑版）");return;}
   var vn=parent.Find("VN Cut");var lp=parent.Find("LP Cut");
   var v=vn?vn.GetComponent<Collider2D>():null;var l=lp?lp.GetComponent<Collider2D>():null;
   if(!v||!l||!v.enabled||!l.enabled){SetTmp(music,"（视觉小说版）                         （专辑版）");return;}
   var existing=parent.Find("HLMZh LP annotation");
   var right=existing?existing.GetComponent<TextMeshPro>():null;
   if(!right) {
    // Do not clone the original GameObject: it also carries RussianTranslationHelper.Awake.
    var go=new GameObject("HLMZh LP annotation",typeof(RectTransform),typeof(TextMeshPro));
    go.transform.SetParent(parent,false);
    right=go.GetComponent<TextMeshPro>();
    var src=music.rectTransform;var dst=right.rectTransform;
    dst.anchorMin=src.anchorMin;dst.anchorMax=src.anchorMax;dst.pivot=src.pivot;dst.sizeDelta=src.sizeDelta;
    dst.localScale=src.localScale;dst.localRotation=src.localRotation;dst.localPosition=src.localPosition;
    right.fontSize=music.fontSize;right.fontStyle=music.fontStyle;right.color=music.color;
    right.enableAutoSizing=music.enableAutoSizing;right.fontSizeMin=music.fontSizeMin;right.fontSizeMax=music.fontSizeMax;
    right.enableWordWrapping=false;right.richText=music.richText;right.alignment=music.alignment;
    var mr=music.GetComponent<MeshRenderer>();var rr=right.GetComponent<MeshRenderer>();
    if(mr&&rr){rr.sortingLayerID=mr.sortingLayerID;rr.sortingOrder=mr.sortingOrder;}
   }
   SetTmp(music,"（视觉小说版）");SetTmp(right,"（专辑版）");
   music.horizontalAlignment=HorizontalAlignmentOptions.Center;right.horizontalAlignment=HorizontalAlignmentOptions.Center;
   var p=music.rectTransform.position;music.rectTransform.position=new Vector3(v.bounds.center.x,p.y,p.z);
   right.rectTransform.position=new Vector3(l.bounds.center.x,p.y,p.z);
  }
  public static void UI(object obj) {
   if(!Chinese)return;
   switch(obj.GetType().Name) {
    case "DeleteSaveRussianTranslation": Set(Field(obj,"text") as Text,"确定要删除吗？");ConfirmButton(Field(obj,"yes") as Text,"是");ConfirmButton(Field(obj,"no") as Text,"否");break;
    case "MenuRussianTranslation": PauseButton(Field(obj,"saveText") as Text,"保存游戏");PauseButton(Field(obj,"exitText") as Text,"返回主菜单");Set(Field(obj,"volumeText") as Text,"音量：");break;
    case "SaveRussianTranslation": Set(Field(obj,"saveText") as Text,"选择存档");break;
    case "RussianTranslationHelper":
     var helper=(Component)obj;
     helper.gameObject.SetActive(true);
     SetTmp(Field(obj,"intensity") as TMP_Text,"（VHS滤镜强度）");SetTmp(Field(obj,"off") as TMP_Text,"（关闭）");SetTmp(Field(obj,"low") as TMP_Text,"（低）");SetTmp(Field(obj,"normal") as TMP_Text,"（正常）");SetTmp(Field(obj,"play") as TMP_Text,"（开始）");MusicLabels(Field(obj,"music") as TMP_Text);break;
   }
  }
  public static void LoadLabel(object obj){if(!Chinese||!Fonts())return; var t=Field(obj,"text") as Text;if(t){var value=t.text;if(value=="-- NEW SAVE --")value="-- 新存档 --";else if(value.StartsWith("Save ",StringComparison.Ordinal))value="存档 "+value.Substring(5);Set(t,value);return;}var mt=Field(obj,"text") as TMP_Text;if(mt){var value=mt.text;if(value=="-- NEW SAVE --")value="-- 新存档 --";else if(value.StartsWith("Save ",StringComparison.Ordinal))value="存档 "+value.Substring(5);SetTmp(mt,value);}} public static bool LoadChineseTranslation(object obj){if(!Chinese)return false;try{var path=Path.Combine(Application.streamingAssetsPath,"Translations/chinese.tra");var lines=File.ReadAllLines(path);if(lines.Length!=638)throw new InvalidDataException("Expected 638 translated lines");foreach(var line in lines)if(string.IsNullOrWhiteSpace(line))throw new InvalidDataException("Empty line");var field=obj.GetType().GetField("translation",flags);if(field==null)throw new MissingFieldException("Translator.translation");field.SetValue(obj,lines);translationReady=true;}catch(Exception e){translationReady=false;OPTIONS.instance.Language="english";Debug.LogWarning("HLM Chinese fallback to English: "+e.Message);}return true;} public static bool CanTranslate(object obj){if(!Chinese)return true;var lines=Field(obj,"translation") as string[];return translationReady&&lines!=null&&lines.Length==638;} public static void ScanMenu(object obj){
   if(!Chinese)return;var c=(Component)obj;
   foreach(var t in Resources.FindObjectsOfTypeAll<TMP_Text>()) {
    if(!t.gameObject.scene.IsValid()||t.gameObject.scene!=c.gameObject.scene)continue;
    if(t.text=="-- NEW SAVE --")SetTmp(t,"-- 新存档 --");
    else if(t.text=="SELECT SAVE SLOT")SetTmp(t,"选择存档");
    else if(t.text=="Are you sure?")SetTmp(t,"确定要删除吗？");
    else if(t.text=="Yes")SetTmp(t,"是");
    else if(t.text=="No")SetTmp(t,"否");
   }
  }
 }
}





