'use strict';
'require view';
'require rpc';
'require ui';

var callServiceList = rpc.declare({
	object: 'rc',
	method: 'list',
	params: [ 'name' ],
	expect: { '': {} }
});

var callServiceInit = rpc.declare({
	object: 'rc',
	method: 'init',
	params: [ 'name', 'action' ],
	expect: { result: false }
});

function buildDaedUrl() {
	var host = window.location.hostname || '192.168.0.1';
	if (host.indexOf(':') !== -1 && host.charAt(0) !== '[')
		host = '[' + host + ']';
	return window.location.protocol + '//' + host + ':2023/';
}

function isServiceRunning(listData) {
	return !!(listData && listData.daed && listData.daed.running);
}

return view.extend({
	load: function() {
		return L.resolveDefault(callServiceList('daed'), {});
	},

	render: function(listData) {
		var running = isServiceRunning(listData);
		var url = buildDaedUrl();

		var dot = E('span', {
			'style': 'display:inline-block;width:8px;height:8px;border-radius:50%;flex-shrink:0;background:' +
				(running ? '#10b981' : '#94a3b8') + ';'
		});

		var statusText = E('span', {
			'style': 'font-size:12px;color:var(--text-color-secondary, #64748b);'
		}, [ running ? '运行中 · :2023' : '未运行' ]);

		var iframe = E('iframe', {
			'src': url,
			'title': 'Rust DAED 控制台',
			'allow': 'clipboard-read; clipboard-write',
			'style': 'width:100%;height:100%;border:0;display:block;background:transparent;'
		});

		var frameWrap = E('div', {
			'style': 'width:100%;height:calc(100vh - 150px);min-height:580px;border:1px solid var(--border-color-medium, rgba(148,163,184,0.28));border-radius:10px;overflow:hidden;background:var(--background-color-high, #ffffff);'
		}, [ iframe ]);

		var actionBtn = E('button', {
			'type': 'button',
			'class': running ? 'btn cbi-button' : 'btn cbi-button cbi-button-apply',
			'style': 'padding:4px 12px;font-size:12px;min-height:28px;'
		}, [ running ? '重载配置' : '启动服务' ]);

		var refreshBtn = E('button', {
			'type': 'button',
			'class': 'btn cbi-button',
			'style': 'padding:4px 12px;font-size:12px;min-height:28px;'
		}, [ '刷新面板' ]);

		var openLink = E('a', {
			'href': url,
			'target': '_blank',
			'rel': 'noopener noreferrer',
			'class': 'btn cbi-button',
			'style': 'padding:4px 12px;font-size:12px;min-height:28px;text-decoration:none;display:inline-flex;align-items:center;'
		}, [ '新窗口打开 ↗' ]);

		function syncStatus(nextRunning) {
			running = nextRunning;
			dot.style.background = running ? '#10b981' : '#94a3b8';
			statusText.textContent = running ? '运行中 · :2023' : '未运行';
			actionBtn.textContent = running ? '重载配置' : '启动服务';
			actionBtn.className = running ? 'btn cbi-button' : 'btn cbi-button cbi-button-apply';
		}

		function refreshState(reloadFrame) {
			return L.resolveDefault(callServiceList('daed'), {}).then(function(res) {
				syncStatus(isServiceRunning(res));
				if (reloadFrame)
					iframe.src = url;
			});
		}

		actionBtn.addEventListener('click', function() {
			var action = running ? 'reload' : 'start';
			actionBtn.disabled = true;
			callServiceInit('daed', action).then(function() {
				ui.addNotification(null, E('p', {}, [
					running ? '已触发 Rust DAED 配置重载。' : '正在启动 Rust DAED 服务。'
				]), 'info');
			}).catch(function(err) {
				ui.addNotification(null, E('p', {}, [
					'操作失败：' + (err && err.message ? err.message : String(err))
				]), 'danger');
			}).finally(function() {
				window.setTimeout(function() {
					actionBtn.disabled = false;
					refreshState(true);
				}, 1500);
			});
		});

		refreshBtn.addEventListener('click', function() {
			refreshState(true);
		});

		var toolbar = E('div', {
			'style': 'display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;min-height:40px;padding:6px 12px;margin-bottom:10px;border:1px solid var(--border-color-medium, rgba(148,163,184,0.28));border-radius:10px;background:var(--background-color-high, #ffffff);'
		}, [
			E('div', { 'style': 'display:flex;align-items:center;gap:8px;' }, [
				dot,
				E('strong', { 'style': 'font-size:14px;' }, [ 'Rust DAED' ]),
				statusText
			]),
			E('div', { 'style': 'display:flex;align-items:center;flex-wrap:wrap;gap:6px;' }, [
				actionBtn,
				refreshBtn,
				openLink
			])
		]);

		function fitHeight() {
			var top = frameWrap.getBoundingClientRect().top;
			if (!top || top < 0)
				top = 132;
			var h = Math.max(580, Math.floor(window.innerHeight - top - 16));
			frameWrap.style.height = h + 'px';
		}

		window.addEventListener('resize', fitHeight);
		window.requestAnimationFrame(function() {
			fitHeight();
			window.setTimeout(fitHeight, 120);
		});

		return E('div', { 'class': 'cbi-map', 'style': 'margin:0;padding:0;' }, [
			toolbar,
			frameWrap
		]);
	},

	handleSaveApply: null,
	handleSave: null,
	handleReset: null
});
