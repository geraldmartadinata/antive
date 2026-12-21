// Regret Lab research experiment trained only on fictional scenes.
(() => {
  "use strict";
  const trained = {"version":"antive-regret-ebm-fiction-1","intercept":-0.2132401215275424,"domains":{"planned":[true,false],"urge":[0,1,2,3,4,5],"promoActive":[true,false],"deadlineContext":["none","documented","uncertain"],"compared":[true,false],"need":["essential_replacement","planned_use","discretionary"],"headroom":["clear","tight","short"]},"terms":[{"feature":"planned","levels":{"false":1,"true":2},"scores":[0.7167743241064154,-0.1597074496306095,0.013310243449451808,0.0]},{"feature":"urge","levels":{"0":1,"1":2,"2":3,"3":4,"4":5,"5":6},"scores":[1.6274780028134772,1.2040781143400838,0.1626194281265163,-0.29895926639482223,-1.1021335301878892,0.08246709986539162,0.2243569671758785,0.0]},{"feature":"promoActive","levels":{"false":1,"true":2},"scores":[-1.052468133887402,-0.0017677935064086357,0.053150819391316204,0.0]},{"feature":"deadlineContext","levels":{"documented":1,"none":2,"uncertain":3},"scores":[-0.6944372889852343,-0.41203431472686736,0.20415553701598033,0.7591639759803819,0.0]},{"feature":"compared","levels":{"false":1,"true":2},"scores":[2.24562314294057,0.8932866015922588,-0.7730961225616355,0.0]},{"feature":"need","levels":{"discretionary":1,"essential_replacement":2,"planned_use":3},"scores":[0.0,0.8108235777900865,-0.2693575323986502,-0.29162917779011027,0.0]},{"feature":"headroom","levels":{"clear":1,"short":2,"tight":3},"scores":[0.5661457986207454,-0.03814626730238368,0.12230299304993394,0.011131529540721483,0.0]}]};
  const fields = Object.keys(trained.domains);
  const allowed = (key,value) => value === null || trained.domains[key].includes(value);
  function assess(input) {
    if (!input || typeof input !== "object" || Array.isArray(input) ||
        Reflect.ownKeys(input).some(key => !fields.includes(key))) return {status:"invalid"};
    const read = Object.getOwnPropertyDescriptors(input);
    const values = [];
    for (const feature of fields) {
      const descriptor = read[feature];
      if (descriptor && !Object.hasOwn(descriptor,"value")) return {status:"invalid"};
      const value = descriptor ? descriptor.value : null;
      if (!allowed(feature,value)) return {status:"invalid"};
      values.push(value);
    }
    if (values.filter(value=>value!==null).length < 4 ||
        (values[0] === null && values[1] === null)) return {status:"insufficient"};
    const contributions = trained.terms.map(({feature,levels,scores},index) => {
      const val = values[index], key = String(val);
      const bin = val === null ? 0 : Object.hasOwn(levels,key) ? levels[key] : scores.length-1;
      return {feature,value:scores[bin],missing:val===null};
    });
    const base=trained.intercept, margin=contributions.reduce((sum,x)=>sum+x.value,base);
    return Number.isFinite(margin) ? {status:"research",margin,base,contributions} : {status:"invalid"};
  }
  window.AntiveRegretModel=Object.freeze({version:trained.version,assess});
})();
