(() => {
  "use strict";
  const version=4, maximum=40, agreementMax=5;
  const legacy=[
    ["planned",2,true], ["urge",3,false], ["pressure",1,false],
    ["compared",1,true], ["considerTomorrow",1,true],
  ];
  const dimensions=[
    ["planned",0,false], ["urge",6,false], ["pressure",2,false],
    ["compared",0,false], ["considerTomorrow",0,false],
  ];
  const order=Object.freeze(dimensions.map(([key])=>key));
  const create=()=>({version,planned:null,urge:null,pressure:null,compared:null,considerTomorrow:null});
  const bandFor=points=>points<=15 ? "light" : points<=25 ? "reflect" : "pause";
  const invalid=()=>({status:"invalid",min:null,max:null,band:null,next:null});

  function analyze(context) {
    if (!context || typeof context!=="object" || Array.isArray(context) ||
        Reflect.ownKeys(context).length!==order.length+1 || !Object.hasOwn(context,"version") ||
        ![3,version].includes(context.version) || order.some(key=>!Object.hasOwn(context,key))) return invalid();

    let min=0, max=maximum, answered=0, next=null;
    for (const [key,weight,invert] of context.version===3?legacy:dimensions) {
      const value=context[key];
      if (value===null) { next ??= key; continue; }
      if (!Number.isInteger(value) || value<0 || value>agreementMax || next!==null ||
          (answered>=2 && bandFor(min)===bandFor(max))) return invalid();
      const contribution=weight*(invert ? agreementMax-value : value);
      min+=contribution;
      max-=weight*agreementMax-contribution;
      answered++;
    }
    // The first two questions are mandatory; later answers only narrow an unsettled range.
    const stable=answered>=2 && bandFor(min)===bandFor(max);
    return {status:stable ? "ready" : "incomplete", min, max,
      band:stable ? bandFor(min) : null, next:stable ? null : next};
  }

  const nextQuestion=context=>analyze(context).next;
  window.AntiveSocratic=Object.freeze({version,maximum,order,create,analyze,nextQuestion});
})();
