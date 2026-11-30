/* Consultation requests without a backend: every request form on the site posts here, and this forwards it to a
   Google Apps Script web app (tools/consult_apps_script.gs) that writes a sheet row and mails the owner. */
(function () {
  // Paste the web app URL from Apps Script "배포 > 새 배포" here, then rebuild. Empty = requests can't be sent yet.
  var ENDPOINT = 'https://script.google.com/macros/s/AKfycbzg-aAfi_Gva_ycTvqvN2-RgKMABomqmJXmusilPow0wlaBfUJ_Mtw5rGRgYcF8EKSBew/exec';
  var PHONE = '070-8652-7471';
  // same choices as the original popups (sub3010/input)
  var SIDO = ['강원', '경기', '경남', '경북', '광주', '대구', '대전', '부산', '서울', '세종', '울산', '인천', '전남', '전북', '제주', '충남', '충북'];
  // 시구군 per 시도, as the original's /user/sub3010/get_gugun_select answers ('|' separated; 세종 has none)
  var GUGUN = {
    '강원': '강릉시|고성군|동해시|삼척시|속초시|양구군|양양군|영월군|원주시|인제군|정선군|철원군|춘천시|태백시|평창군|홍천군|화천군|횡성군',
    '경기': '가평군|고양시 덕양구|고양시 일산동구|고양시 일산서구|과천시|광명시|광주시|구리시|군포시|김포시|남양주시|동두천시|부천시 소사구|부천시 오정구|부천시 원미구|성남시 분당구|성남시 수정구|성남시 중원구|수원시 권선구|수원시 영통구|수원시 장안구|수원시 팔달구|시흥시|안산시 단원구|안산시 상록구|안성시|안양시 동안구|안양시 만안구|양주시|양평군|여주시|연천군|오산시|용인시 기흥구|용인시 수지구|용인시 처인구|의왕시|의정부시|이천시|파주시|평택시|포천시|하남시|화성시',
    '경남': '거제시|거창군|고성군|김해시|남해군|밀양시|사천시|산청군|양산시|의령군|진주시|창녕군|창원시 마산합포구|창원시 마산회원구|창원시 성산구|창원시 의창구|창원시 진해구|통영시|하동군|함안군|함양군|합천군',
    '경북': '경산시|경주시|고령군|구미시|군위군|김천시|문경시|봉화군|상주시|성주군|안동시|영덕군|영양군|영주시|영천시|예천군|울릉군|울진군|의성군|청도군|청송군|칠곡군|포항시 남구|포항시 북구',
    '광주': '광산구|남구|동구|북구|서구',
    '대구': '남구|달서구|달성군|동구|북구|서구|수성구|중구',
    '대전': '대덕구|동구|서구|유성구|중구',
    '부산': '강서구|금정구|기장군|남구|동구|동래구|부산진구|북구|사상구|사하구|서구|수영구|연제구|영도구|중구|해운대구',
    '서울': '강남구|강동구|강북구|강서구|관악구|광진구|구로구|금천구|노원구|도봉구|동대문구|동작구|마포구|서대문구|서초구|성동구|성북구|송파구|양천구|영등포구|용산구|은평구|종로구|중구|중랑구',
    '세종': '',
    '울산': '남구|동구|북구|울주군|중구',
    '인천': '강화군|계양구|남구|남동구|동구|부평구|서구|연수구|옹진군|중구',
    '전남': '강진군|고흥군|곡성군|광양시|구례군|나주시|담양군|목포시|무안군|보성군|순천시|신안군|여수시|영광군|영암군|완도군|장성군|장흥군|진도군|함평군|해남군|화순군',
    '전북': '고창군|군산시|김제시|남원시|무주군|부안군|순창군|완주군|익산시|임실군|장수군|전주시 덕진구|전주시 완산구|정읍시|진안군',
    '제주': '서귀포시|제주시',
    '충남': '계룡시|공주시|금산군|논산시|당진시|보령시|부여군|서산시|서천군|아산시|예산군|천안시 동남구|천안시 서북구|청양군|태안군|홍성군',
    '충북': '괴산군|단양군|보은군|영동군|옥천군|음성군|제천시|증평군|진천군|청주시 상당구|청주시 서원구|청주시 청원구|청주시 흥덕구|충주시'
  };
  window.consult_gugun = function (sido) { return (GUGUN[sido] || '').split('|').filter(Boolean); };
  var HOPE = ['바로상담 요청', '오전 10:00~11:30', '점심 11:30~13:30', '오후 13:30~18:00', '시간 상관없음'];
  var KBN = { '300': '셀프관리', '200': '방문관리', '100': '관리없음' };

  function product() {
    var no = document.getElementById('product_no');
    var ld = document.querySelector('script[type="application/ld+json"]');
    var name = '';
    try { name = ld ? (JSON.parse(ld.textContent.replace(/,\s*([}\]])/g, '$1')).name || '') : ''; } catch (e) {}
    var t = document.title.split('|')[0].split(']').pop().replace(/^렌탈/, '').trim();  // promo tags nest: "[[단 하루] ..!] 이름"
    return { no: no ? no.value : '', name: t || name };
  }

  function selected(id) {
    var s = document.getElementById(id);
    return s && s.options && s.selectedIndex >= 0 ? s.options[s.selectedIndex].text.trim() : '';
  }

  function text(sel) {
    var e = document.querySelector(sel);
    return e ? e.textContent.trim() : '';
  }

  function send(data, done, okMsg) {
    if (!ENDPOINT) {
      alert('현재 온라인 접수 준비 중입니다.\n' + PHONE + ' 로 전화 주시면 바로 상담해 드리겠습니다.');
      return;
    }
    data.page = location.href;
    var body = new URLSearchParams();
    Object.keys(data).forEach(function (k) { body.append(k, data[k] == null ? '' : String(data[k])); });
    // Apps Script answers with a redirect the browser can't read cross-origin, so success = the request went out
    fetch(ENDPOINT, { method: 'POST', mode: 'no-cors', body: body }).then(function () {
      alert(okMsg || '상담 신청이 접수되었습니다.\n확인 후 빠르게 연락드리겠습니다.');
      if (done) done();
    }, function () {
      alert('접수 중 문제가 발생했습니다.\n' + PHONE + ' 로 전화 주세요.');
    });
  }

  function digits(v) { return String(v).replace(/[^0-9]/g, ''); }
  function validPhone(v) { return /^0\d{8,10}$/.test(digits(v)); }
  function validMobile(v) { return /^010\d{8}$/.test(digits(v)); }  // the original order popup accepts 010 only
  function hyphen(v) {
    var d = digits(v).slice(0, 11);
    if (d.indexOf('02') === 0) return d.replace(/^(02)(\d{3,4})(\d{4})$/, '$1-$2-$3');
    return d.replace(/^(\d{3})(\d{3,4})(\d{4})$/, '$1-$2-$3');
  }
  function comma(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }

  // saved copies of the original server's answers (same files tools/mock.js reads)
  function mock(ep, key) {
    return fetch('/mock/' + ep + '/' + encodeURIComponent(encodeURIComponent(key)) + '.json').then(function (r) {
      if (!r.ok) throw 0;
      return r.json();
    });
  }

  var css = '#cs-modal{position:fixed;inset:0;z-index:100000;background:rgba(0,0,0,.55);display:flex;align-items:center;justify-content:center;padding:16px}' +
    '#cs-modal .cs-box{background:#fff;width:100%;max-width:460px;max-height:92vh;overflow:auto;border-top:4px solid #e60012;padding:28px 24px;font-family:"Malgun Gothic","Apple SD Gothic Neo",sans-serif;color:#333;box-sizing:border-box}' +
    '#cs-modal h2{margin:0 0 6px;font-size:22px}#cs-modal .cs-sub{margin:0 0 18px;font-size:14px;color:#666}' +
    '#cs-modal label{display:block;margin:12px 0 4px;font-size:14px;font-weight:700}' +
    '#cs-modal input[type=text],#cs-modal input[type=tel],#cs-modal textarea,#cs-modal select{width:100%;box-sizing:border-box;border:1px solid #ccc;padding:10px;font-size:15px;background:#fff}' +
    '#cs-modal textarea{height:70px;resize:vertical}#cs-modal .cs-prod{background:#f5f5f5;padding:10px;font-size:14px}' +
    '#cs-modal .cs-est{border:1px solid #eee;padding:12px;font-size:14px;line-height:1.8}#cs-modal .cs-est b{color:#e60012;font-size:18px}#cs-modal .cs-est s{color:#999}' +
    '#cs-modal .cs-row{display:flex;gap:6px}#cs-modal .cs-row>*{flex:1}' +
    '#cs-modal .cs-radio label{display:block;font-weight:400;margin:4px 0}#cs-modal .cs-note{margin:10px 0 0;font-size:12px;color:#888;line-height:1.6}' +
    '#cs-modal .cs-agree{margin-top:14px;font-size:13px}#cs-modal .cs-agree label{display:inline;font-weight:400;margin:0}' +
    '#cs-modal .cs-policy{display:none;margin-top:8px;padding:10px;background:#f9f9f9;font-size:12px;line-height:1.6}' +
    '#cs-modal .cs-btns{display:flex;gap:8px;margin-top:20px}#cs-modal button{flex:1;padding:14px;font-size:16px;border:0;cursor:pointer}' +
    '#cs-modal .cs-ok{background:#e60012;color:#fff}#cs-modal .cs-no{background:#eee;color:#333}' +
    '#cs-modal .cs-tel{display:block;text-align:center;margin-top:14px;font-size:14px;color:#333}';
  // writing a review needs a member login on the original server
  var hide = document.createElement('style');
  hide.textContent = '.pc_review_btn{display:none!important}';
  document.head.appendChild(hide);

  var POLICY = '■ 수집·이용 목적: 렌탈 상담 신청 접수 및 상담 연락<br>■ 수집 항목: 성명, 연락처, 설치지역(주소), 생년월일·성별(렌탈 신청 시), 문의내용<br>' +
    '■ 보유·이용 기간: 상담 완료 후 지체 없이 파기<br>■ 동의를 거부할 수 있으며, 거부 시 온라인 상담 신청이 제한됩니다.<br>주식회사 파이브스톤 · ' + PHONE;

  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function opt(v, t, sel) { return '<option value="' + esc(v) + '"' + (sel ? ' selected' : '') + '>' + esc(t) + '</option>'; }

  // the estimate the page itself is showing for the chosen term
  function pageEstimate() {
    var est = [], term = selected('term_no');
    if (term) est.push(['약정', term]);
    if (selected('color_tx')) est.push(['색상', selected('color_tx')]);
    var kum = text('.rental_kum'), card = text('.rental_card_kum');
    var single = /일시불/.test(term);  // single-payment products carry a price, not a monthly fee
    if (kum && kum !== '0') est.push([single ? '일시불가격' : '월 렌탈료', (single ? '' : '월 ') + kum + '원']);
    if (card && card !== '0' && card !== kum) est.push(['제휴카드 적용 시', (single ? '' : '월 ') + card + '원']);
    if (!est.length) est.push(['견적', '상담 시 안내']);
    return est;
  }

  // opts: {kind: 'free' | 'sms' | 'order', type, product_no, product_nm, model}
  function open(opts) {
    close();
    if (!document.getElementById('cs-style')) {
      var st = document.createElement('style'); st.id = 'cs-style'; st.textContent = css; document.head.appendChild(st);
    }
    var kind = opts.kind || 'free', estimate = kind === 'sms' ? pageEstimate() : null;
    var head = { free: ['온라인 무료상담', '남겨주신 연락처로 상담원이 빠르게 연락드립니다.', '신청하기'],
      sms: ['해당 제품 정보 문자 받기', '남겨주신 번호로 이 제품의 견적 정보를 안내해 드립니다.', '정보 문자 받기'],
      order: [opts.type, '옵션을 선택하고 연락처를 남겨주시면 설치 일정을 안내해 드립니다.', '신청하기'] }[kind];
    var prod = opts.product_nm ? '<div class="cs-prod">' + (kind === 'free' ? '제품명' : '상품') + ' : ' + esc(opts.product_nm) + '</div>' : '';
    var body = '';
    if (kind === 'sms') {
      body = '<div class="cs-est">' + estimate.map(function (r) { return esc(r[0]) + ' : <b>' + esc(r[1]) + '</b>'; }).join('<br>') + '</div>' +
        '<label for="cs-tel">연락처 *</label><input type="tel" id="cs-tel" maxlength="13" placeholder="연락처를 \'-\' 제외하고 입력하세요." autocomplete="tel">' +
        '<p class="cs-note">※ 약정·색상을 바꾸면 위 견적도 바뀝니다. 상세 견적은 문자/전화로 안내해 드립니다.</p>';
    } else {
      if (kind === 'order') {
        var t = document.getElementById('term_no'), c = document.getElementById('color_tx');
        var opts2 = function (s) { return s ? [].map.call(s.options, function (o) { return opt(o.value, o.text.trim(), o.selected); }).join('') : ''; };
        body += (t && t.options.length ? '<label for="cs-term">약정선택</label><select id="cs-term">' + opts2(t) + '</select>' : '') +
          (c && c.options && c.options.length ? '<label for="cs-color">색상선택</label><select id="cs-color">' + opts2(c) + '</select>' : '') +
          '<div class="cs-est" id="cs-price" style="margin-top:10px">' + pageEstimate().filter(function (r) { return r[0] !== '약정' && r[0] !== '색상'; })
            .map(function (r) { return esc(r[0]) + ' : <b>' + esc(r[1]) + '</b>'; }).join('<br>') + '</div>';
      }
      body += '<label for="cs-name">고객명 *</label><input type="text" id="cs-name" maxlength="20" placeholder="' + (kind === 'order' ? '성함을 입력해주세요' : '이름을 입력해주세요') + '" autocomplete="name">' +
        '<label for="cs-tel">연락처 *</label><input type="tel" id="cs-tel" maxlength="13" placeholder="연락처를 \'-\' 제외하고 입력하세요." autocomplete="tel">';
      if (kind === 'order') {
        body += '<label for="cs-birth">주민번호 (앞 6자리 + 뒤 1자리)</label><div class="cs-row"><input type="text" id="cs-birth" maxlength="6" inputmode="numeric" placeholder="생년월일 6자리" autocomplete="off">' +
          '<input type="text" id="cs-sex" maxlength="1" inputmode="numeric" placeholder="뒤 첫 1자리" autocomplete="off" style="flex:0 0 110px"></div>' +
          '<label for="cs-area">설치주소 *</label><input type="text" id="cs-area" maxlength="100" placeholder="예) 서울 서초구 동광로12가길 3, 101동 101호" autocomplete="street-address">' +
          '<label for="cs-combi">결합하실 제품</label><input type="text" id="cs-combi" maxlength="60" placeholder="결합을 원하시면 제품명을 적어주세요 (예: 비데)">';
      } else {
        body += '<label for="cs-sido">설치 지역</label><div class="cs-row"><select id="cs-sido">' + opt('', '시도 선택') + SIDO.map(function (s) { return opt(s, s); }).join('') + '</select>' +
          '<select id="cs-gugun">' + opt('', '시구군 선택') + '</select></div>' +
          '<label>희망상담시간</label><div class="cs-radio">' + HOPE.map(function (h, i) {
            return '<label><input type="radio" name="cs-hope" value="' + esc(h) + '"' + (i ? '' : ' checked') + '> ' + esc(h) + '</label>';
          }).join('') + '</div>';
      }
      body += '<label for="cs-memo">메모</label><textarea id="cs-memo" maxlength="500" placeholder="상담사에게 남기실 메모가 있다면 남겨 주세요."></textarea>' +
        '<p class="cs-note">※ 영업일 기준 순차적으로 상담 전화 드립니다. (야간/주말/공휴일 제외)</p>';
    }
    var m = document.createElement('div');
    m.id = 'cs-modal';
    m.innerHTML = '<div class="cs-box" role="dialog" aria-modal="true" aria-labelledby="cs-title">' +
      '<h2 id="cs-title">' + esc(head[0]) + '</h2><p class="cs-sub">' + esc(head[1]) + '</p>' + prod + body +
      '<input type="text" id="cs-hp" tabindex="-1" autocomplete="off" style="position:absolute;left:-9999px" aria-hidden="true">' +
      '<div class="cs-agree"><input type="checkbox" id="cs-agree" checked> <label for="cs-agree">개인정보 수집 및 이용 동의(필수)</label> ' +
      '<a href="#" class="cs-more">[보기]</a><div class="cs-policy">' + POLICY + '</div></div>' +
      '<div class="cs-btns"><button type="button" class="cs-no">닫기</button><button type="button" class="cs-ok">' + head[2] + '</button></div>' +
      '<a class="cs-tel" href="tel:' + PHONE.replace(/-/g, '') + '">전화 상담 ' + PHONE + '</a></div>';
    document.body.appendChild(m);
    var $ = function (s) { return m.querySelector(s); };
    // pages are laid out 1240px wide even on phones (viewport width=1240), so enlarge the form to a readable size there
    var z = Math.min(window.innerWidth / Math.min(window.innerWidth, screen.width || window.innerWidth), (window.innerWidth - 32) / 460);
    if (z > 1.3) { $('.cs-box').style.zoom = z; $('.cs-box').style.maxHeight = Math.floor(window.innerHeight * 0.92 / z) + 'px'; }

    $('.cs-more').onclick = function (e) { e.preventDefault(); var p = $('.cs-policy'); p.style.display = p.style.display === 'block' ? 'none' : 'block'; };
    $('.cs-no').onclick = close;
    m.addEventListener('click', function (e) { if (e.target === m) close(); });
    document.addEventListener('keydown', onKey);
    $('#cs-tel').addEventListener('blur', function () { this.value = hyphen(this.value); });
    if ($('#cs-sido')) $('#cs-sido').onchange = function () {
      $('#cs-gugun').innerHTML = opt('', '시구군 선택') + window.consult_gugun(this.value).map(function (g) { return opt(g, g); }).join('');
    };

    var price = '';  // text of the price box, sent with an order
    if (kind === 'order' && $('#cs-term') && opts.product_no) {
      price = $('#cs-price').innerHTML.replace(/<br>/g, ' / ').replace(/<[^>]+>/g, '');
      var showPrice = function () {
        mock('ajax_prod_term_info_hwi', 'product_no=' + opts.product_no + '&term_no=' + $('#cs-term').value).then(function (r) {
          var d = r.data || {}, single = !d.mon_cnt, rows = [];
          if (d.term_promotion) rows.push('프로모션 : <b>' + esc(d.term_promotion) + '</b>');
          rows.push((single ? '일시불가격' : '예상 월 렌탈료') + ' : ' + (!single && d.jeungsang && d.jeungsang !== d.price_amt ? '<s>' + comma(d.jeungsang) + '원</s> → ' : '') +
            '<b>' + comma(d.price_amt) + '원</b> (VAT포함)');
          if (Number(d.price2_amt) > 0) rows.push('신용카드 할인가 : <b>' + comma(d.price2_amt) + '원</b> (VAT포함)');
          $('#cs-price').innerHTML = rows.join('<br>');
          price = rows.join(' / ').replace(/<[^>]+>/g, '');
        }, function () { $('#cs-price').innerHTML = '견적 : <b>상담 시 안내</b>'; price = ''; });
      };
      $('#cs-term').onchange = showPrice;
      // the page's own select holds one care type; the original popup lists every care type's terms
      var kbns = [].map.call(document.querySelectorAll('.term_adm_select[id^="select_"]'), function (e) { return e.id.slice(7); });  // care types this product offers
      Promise.all(kbns.map(function (k) {
        return mock('term_select_box', 'kbn=' + k + '&product_no=' + opts.product_no).then(function (r) {
          var out = [], re = /<option value='([^']*)'[^>]*>([^<]*)</g, x;
          while ((x = re.exec(r.data || ''))) out.push([x[1], (KBN[k] || k) + '_' + x[2].trim()]);
          return out;
        }, function () { return []; });
      })).then(function (groups) {
        var all = [].concat.apply([], groups), cur = $('#cs-term') && $('#cs-term').value;
        if (!all.length || !document.getElementById('cs-modal')) return;
        $('#cs-term').innerHTML = all.map(function (o) { return opt(o[0], o[1], o[0] === cur); }).join('');
      });
      showPrice();
    }

    $('.cs-ok').onclick = function () {
      var name = $('#cs-name') ? $('#cs-name').value.trim() : '', tel = hyphen($('#cs-tel').value.trim());
      var val = function (s) { return $(s) ? $(s).value.trim() : ''; };
      if (kind !== 'sms' && !name) { alert('신청자명을 입력해 주세요.'); $('#cs-name').focus(); return; }
      if (!tel) { alert('연락처를 입력해 주세요.'); $('#cs-tel').focus(); return; }
      if (kind === 'order' ? !validMobile(tel) : !validPhone(tel)) {
        alert(kind === 'order' ? '휴대폰번호 형식에 맞춰 입력해 주세요' : '사용가능한 연락처를 입력해주세요'); $('#cs-tel').focus(); return;
      }
      if (kind === 'order' && !val('#cs-area')) { alert('신청자 주소를 입력해 주세요.'); $('#cs-area').focus(); return; }
      if (!$('#cs-agree').checked) { alert('개인정보 처리방침에 동의해주세요'); return; }
      if ($('#cs-hp').value) { close(); return; }  // bot filled the hidden field
      var hope = m.querySelector('input[name="cs-hope"]:checked');
      var sel = function (s) { var e = $(s); return e && e.selectedIndex >= 0 ? e.options[e.selectedIndex].text : ''; };
      // the sheet's columns are fixed (consult_apps_script.gs), so the extra inputs ride in 설치지역 / 문의내용 / 견적
      var est = kind === 'sms' ? estimate.map(function (r) { return r[0] + ': ' + r[1]; }).join(' / ') :
        kind === 'order' ? [sel('#cs-term') && '약정: ' + sel('#cs-term'), sel('#cs-color') && '색상: ' + sel('#cs-color'), price].filter(Boolean).join(' / ') : '';
      var birth = digits(val('#cs-birth')), sex = digits(val('#cs-sex'));
      if (kind === 'order' && (birth || sex) && !(birth.length === 6 && sex.length === 1)) { alert('주민번호 앞 6자리와 뒤 1자리를 입력해 주세요.'); $('#cs-birth').focus(); return; }
      var memo = [hope && '[희망상담시간] ' + hope.value, birth && '[주민번호 앞6+1] ' + birth + '-' + sex, val('#cs-combi') && '[결합제품] ' + val('#cs-combi'), val('#cs-memo')].filter(Boolean).join(' / ');
      send({
        type: opts.type, name: name || '(문자 요청)', tel: tel,
        area: kind === 'order' ? val('#cs-area') : [val('#cs-sido'), val('#cs-gugun')].filter(Boolean).join(' '), memo: memo,
        product_no: opts.product_no || '', product_nm: opts.product_nm || '', estimate: est
      }, close, kind === 'sms' ? '접수되었습니다.\n남겨주신 번호로 제품 정보를 안내해 드리겠습니다.' : '');
    };
    (kind === 'sms' ? $('#cs-tel') : $('#cs-name')).focus();
  }

  function onKey(e) { if (e.key === 'Escape') close(); }
  function close() {
    var m = document.getElementById('cs-modal');
    if (m) m.parentNode.removeChild(m);
    document.removeEventListener('keydown', onKey);
  }

  function productOpts(type, kind) {
    var p = product();
    return { kind: kind, type: type, product_no: p.no, product_nm: p.no ? p.name : '' };
  }

  window.consult_open = open;

  // free consultation links/buttons (menu, banners, product pages) all call f_free_request
  window.f_free_request = function (no, nm) {
    var o = productOpts('무료상담 신청', 'free');
    if (no && no !== o.product_no) { o.product_no = no; o.product_nm = nm || ''; }  // page title beats the bare model code
    open(o);
  };

  // the site's own inline forms (bottom bar, B2B, partner) validate and then call post_goto -> rewritten to this
  window.consult_send = function (url, parm) {
    var at = location.pathname;
    var type = 'b_name' in parm ? '사업자/단체 견적 문의' : /sub4015/.test(at) ? '파트너점 모집 문의' : /sub3010/.test(url) ? '온라인 무료상담' : '하단 상담 신청';
    var p = product();
    send({
      type: type, name: parm.mb_nm || parm.b_name || parm.ft_mb_nm || '', tel: parm.tel_no || parm.b_tel_no || parm.ft_tel_no || '',
      company: parm.b_company || '', email: parm.b_email || '', area: parm.area || '', memo: parm.memo_tx || '',
      product_no: p.no, product_nm: p.no ? p.name : ''
    }, function () {
      ['ft_mb_nm', 'ft_tel_no', 'b_company', 'b_name', 'b_tel_no', 'b_email', 'memo_tx', 'mb_nm', 'tel_no'].forEach(function (id) {
        var e = document.getElementById(id); if (e) e.value = '';
      });
    });
  };

  // product-page buttons whose original handlers opened server-rendered popups; capture runs before those handlers
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('.pc_rent_save_btn, #prod_sms_btn, .CS_Review_btn');
    if (!t) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    if (t.classList.contains('CS_Review_btn')) {
      location.href = '/user/review.html';  // 가입후기: the popup needed the server; the saved review list is the same content
    } else if (t.id === 'prod_sms_btn') {
      open(productOpts('3초 견적', 'sms'));  // original: /user/prod_sms = phone number only, product info sent by text
    } else {
      // original: /user/product_detail/ajax_ord_input_html = term, colour, price, name, mobile, address
      open(productOpts(t.textContent.replace(/\s+/g, ' ').trim() || '렌탈 상담', 'order'));
    }
  }, true);

  // The right quick menu is fixed, 234px wide, beside a 1200px page. On a narrower window or a phone it lies over the
  // page's right edge (sort buttons, the 빠른설치 ribbon button, banners), so start it folded there, as its own 메뉴접기 does.
  function foldRightMenu() {
    var w = document.getElementById('diFixRightWrap');
    if (!w) return;  // also when the visitor opened it on an earlier page: left open it covers the same buttons again
    var touch = window.matchMedia && window.matchMedia('(pointer:coarse)').matches;
    if (!touch && document.documentElement.clientWidth >= 1200 + (234 + 39) * 2) return;  // 39px: the tab buttons on its left edge
    w.style.right = '-234px';
    var o = w.querySelector('.dcBtnOpen2'), c = w.querySelector('.dcBtnClose2');
    if (o) o.style.display = 'block';
    if (c) c.style.display = 'none';
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', foldRightMenu); else foldRightMenu();
  window.addEventListener('load', foldRightMenu);
})();
