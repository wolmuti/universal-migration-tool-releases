// Shortcode [wolmuti_download] in 5 lingue con riconoscimento del sistema (policy 1, 9, 13, 31).
// Da sostituire alla funzione omonima nello snippet «wolmuti Software» di wolmuti.com (non ancora applicato).
add_shortcode('wolmuti_download', function ($atts) {
	$a = shortcode_atts(['app' => 'gestionale-base', 'lang' => 'it'], $atts);
	$cfg = wolmuti_sw_config();
	if (empty($cfg[$a['app']])) {
		return '';
	}
	$c = $cfg[$a['app']];
	$lang = in_array($a['lang'], ['it', 'en', 'fr', 'pt', 'es'], true) ? $a['lang'] : 'en';
	$en = $lang !== 'it';
	$T = [
		'it' => ['versione' => 'versione', 'beta' => 'Questa è una versione di prova gratuita: può contenere errori. È fornita senza garanzie e wolmuti non si assume responsabilità per problemi o danni al computer o ai dati, nei limiti di legge. Fai backup regolari. Il programma non è ancora firmato digitalmente: Windows e macOS possono mostrare un avviso; la firma arriverà con la versione ufficiale. A ogni installazione o aggiornamento il programma invia un messaggio anonimo per le nostre statistiche interne (disattivabile).', 'video' => 'Guarda il video su YouTube', 'manuale' => 'Manuale d\'uso', 'tuo' => 'Consigliato per il tuo computer', 'altri' => 'Puoi sempre scegliere un altro file qui sotto.', 'licenza' => 'Licenza', 'impronte' => 'Impronte SHA-256', 'sorgente' => 'Codice sorgente', 'accetti' => 'Scaricando e installando accetti la licenza d\'uso e le condizioni della beta, mostrate durante l\'installazione e al primo avvio. Assistenza e segnalazioni: '],
		'en' => ['versione' => 'version', 'beta' => 'This is a free test version: it may contain bugs. It is provided without warranty and wolmuti accepts no liability for problems or damage to your computer or data, within the limits of the law. Make regular backups. The program is not digitally signed yet: Windows and macOS may show a warning; signing will come with the official release. On every installation or update the program sends an anonymous message for our internal statistics (can be turned off).', 'video' => 'Watch the video on YouTube', 'manuale' => 'User guide', 'tuo' => 'Recommended for your computer', 'altri' => 'You can always choose another file below.', 'licenza' => 'License', 'impronte' => 'SHA-256 checksums', 'sorgente' => 'Source code', 'accetti' => 'By downloading and installing you accept the license and beta terms, shown during installation and on first launch. Support and reports: '],
		'fr' => ['versione' => 'version', 'beta' => 'Ceci est une version d\'essai gratuite : elle peut contenir des erreurs. Elle est fournie sans garantie et wolmuti décline toute responsabilité pour les problèmes ou dommages à l\'ordinateur ou aux données, dans les limites de la loi. Fais des sauvegardes régulières. Le programme n\'est pas encore signé numériquement : Windows et macOS peuvent afficher un avertissement ; la signature arrivera avec la version officielle. À chaque installation ou mise à jour, le programme envoie un message anonyme pour nos statistiques internes (désactivable).', 'video' => 'Voir la vidéo sur YouTube', 'manuale' => 'Guide d\'utilisation', 'tuo' => 'Conseillé pour ton ordinateur', 'altri' => 'Tu peux toujours choisir un autre fichier ci-dessous.', 'licenza' => 'Licence', 'impronte' => 'Empreintes SHA-256', 'sorgente' => 'Code source', 'accetti' => 'En téléchargeant et en installant, tu acceptes la licence et les conditions de la bêta, affichées à l\'installation et au premier démarrage. Assistance et signalements : '],
		'pt' => ['versione' => 'versão', 'beta' => 'Esta é uma versão de teste gratuita: pode conter erros. É fornecida sem garantias e a wolmuti não assume responsabilidade por problemas ou danos no computador ou nos dados, nos limites da lei. Faz cópias de segurança regulares. O programa ainda não tem assinatura digital: o Windows e o macOS podem mostrar um aviso; a assinatura chega com a versão oficial. Em cada instalação ou atualização o programa envia uma mensagem anónima para as nossas estatísticas internas (pode ser desativada).', 'video' => 'Ver o vídeo no YouTube', 'manuale' => 'Manual de utilização', 'tuo' => 'Recomendado para o teu computador', 'altri' => 'Podes sempre escolher outro ficheiro abaixo.', 'licenza' => 'Licença', 'impronte' => 'Impressões SHA-256', 'sorgente' => 'Código-fonte', 'accetti' => 'Ao transferir e instalar aceitas a licença e as condições da beta, mostradas na instalação e no primeiro arranque. Assistência e comunicações: '],
		'es' => ['versione' => 'versión', 'beta' => 'Esta es una versión de prueba gratuita: puede contener errores. Se ofrece sin garantías y wolmuti no asume responsabilidad por problemas o daños en el ordenador o en los datos, dentro de los límites de la ley. Haz copias de seguridad regulares. El programa aún no está firmado digitalmente: Windows y macOS pueden mostrar un aviso; la firma llegará con la versión oficial. Con cada instalación o actualización el programa envía un mensaje anónimo para nuestras estadísticas internas (se puede desactivar).', 'video' => 'Ver el vídeo en YouTube', 'manuale' => 'Manual de uso', 'tuo' => 'Recomendado para tu ordenador', 'altri' => 'Siempre puedes elegir otro archivo abajo.', 'licenza' => 'Licencia', 'impronte' => 'Huellas SHA-256', 'sorgente' => 'Código fuente', 'accetti' => 'Al descargar e instalar aceptas la licencia y las condiciones de la beta, que se muestran en la instalación y en el primer inicio. Asistencia y avisos: '],
	];
	$t = $T[$lang];
	$pick = function ($base) use ($c, $lang) {
		foreach ([$base . '_' . $lang, $lang !== 'it' ? $base . '_en' : $base . '_it', $base . '_it', $base] as $k) {
			if (!empty($c[$k])) {
				return $c[$k];
			}
		}
		return '';
	};
	$nome = $c['nome_' . $lang] ?? (($en && !empty($c['nome_en'])) ? $c['nome_en'] : $c['nome']);
	$descr = $pick('descrizione');
	if ($descr === '') {
		$descr = $en
			? 'Free management software for micro and small businesses: customers and suppliers, warehouse, quotes, delivery notes, invoices and Italian e-invoice XML (FatturaPA), due dates, automatic backup, single PC or network use (also mixed: a Windows server with Mac or Linux workstations, and vice versa).'
			: 'Gestionale gratuito per micro e piccole imprese: clienti e fornitori, magazzino, preventivi, DDT, fatture e fattura elettronica XML (FatturaPA), scadenzario, backup automatico, uso su un PC o in rete (anche misto: server Windows con postazioni Mac o Linux, e viceversa).';
	}
	$etichetta = function ($f) use ($lang) {
		return $f[$lang] ?? ($f['en'] ?? $f['nome']);
	};
	$os_nomi = ['windows' => 'Windows', 'macos' => 'macOS', 'linux' => 'Linux'];
	ob_start();
	?>
	<div class="wolmuti-dl">
		<style>
			.wolmuti-dl{--wp:#1C74BD;--wa:#5BB8FF;font-family:inherit}
			.wolmuti-dl .wd-beta{display:inline-block;background:var(--wa);color:#0B1F3A;font-weight:800;font-size:12px;letter-spacing:.08em;padding:2px 8px;border-radius:5px;vertical-align:middle}
			.wolmuti-dl .wd-note{background:#EAF4FC;border-left:4px solid var(--wa);padding:12px 16px;border-radius:6px;margin:16px 0;font-size:15px}
			.wolmuti-dl .wd-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:16px;margin:16px 0}
			.wolmuti-dl .wd-card{border:1px solid #DCE3EC;border-radius:12px;padding:16px;background:#fff}
			.wolmuti-dl .wd-card.wd-tuo{border:2px solid var(--wp)}
			.wolmuti-dl .wd-card .wd-tag{display:none;font-size:13px;font-weight:600;color:#155C96;margin:0 0 6px}
			.wolmuti-dl .wd-card.wd-tuo .wd-tag{display:block}
			.wolmuti-dl .wd-card h3{margin:0 0 10px}
			.wolmuti-dl a.wd-btn{display:block;background:#E8F3FC;color:#155C96;text-decoration:none;padding:10px 12px;border-radius:8px;margin:8px 0;font-weight:600;font-size:14px}
			.wolmuti-dl a.wd-btn.wd-primo{background:var(--wp);color:#fff}
			.wolmuti-dl .wd-video{position:relative;padding-top:56.25%;margin:16px 0;border-radius:12px;overflow:hidden}
			.wolmuti-dl .wd-video iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
			.wolmuti-dl small{color:#4F5B70}
		</style>
		<h2><?php echo esc_html($nome); ?> <span class="wd-beta">BETA</span> <small><?php echo esc_html($t['versione'] . ' ' . $c['versione']); ?></small></h2>
		<p><?php echo esc_html($descr); ?></p>
		<div class="wd-note"><strong>BETA.</strong> <?php echo esc_html($t['beta']); ?></div>
		<?php $yt = $pick('youtube'); if ($yt && preg_match('~(?:v=|youtu\.be/|embed/)([A-Za-z0-9_-]{11})~', $yt, $m)) : ?>
			<div class="wd-video"><iframe src="https://www.youtube-nocookie.com/embed/<?php echo esc_attr($m[1]); ?>" title="<?php echo esc_attr($nome); ?>" allow="accelerometer; encrypted-media; picture-in-picture" allowfullscreen loading="lazy"></iframe></div>
			<p><a href="<?php echo esc_url($yt); ?>" target="_blank" rel="noopener"><?php echo esc_html($t['video']); ?></a></p>
		<?php endif; ?>
		<p class="wd-suggerito" hidden><small><?php echo esc_html($t['altri']); ?></small></p>
		<div class="wd-grid">
			<?php foreach ($os_nomi as $os => $label) : $voci = array_values(array_filter($c['file'], function ($f) use ($os) { return $f['os'] === $os; })); if (!$voci) continue; ?>
				<div class="wd-card" data-os="<?php echo esc_attr($os); ?>">
					<p class="wd-tag">✓ <?php echo esc_html($t['tuo']); ?></p>
					<h3><?php echo esc_html($label); ?></h3>
					<?php foreach ($voci as $i => $f) : ?>
						<a class="wd-btn<?php echo $i ? '' : ' wd-primo'; ?>" data-arch="<?php echo esc_attr($f['arch'] ?? ''); ?>" href="<?php echo esc_url(home_url('/scarica/' . $f['nome'])); ?>"><?php echo esc_html($etichetta($f)); ?></a>
					<?php endforeach; ?>
				</div>
			<?php endforeach; ?>
		</div>
		<?php
		$manuali = array_values(array_filter($c['file'], function ($f) { return $f['os'] === 'manuale'; }));
		usort($manuali, function ($x, $y) use ($lang) {
			$p = function ($f) use ($lang) { return ($f['lingua'] ?? '') === $lang ? 0 : ((($f['lingua'] ?? '') === 'en') ? 1 : 2); };
			return $p($x) - $p($y);
		});
		if ($manuali) : ?>
			<div class="wd-card" style="margin:16px 0">
				<h3><?php echo esc_html($t['manuale']); ?></h3>
				<?php foreach ($manuali as $i => $f) : ?>
					<a class="wd-btn<?php echo $i ? '' : ' wd-primo'; ?>" href="<?php echo esc_url(home_url('/scarica/' . $f['nome'])); ?>" target="_blank" rel="noopener"><?php echo esc_html($etichetta($f)); ?></a>
				<?php endforeach; ?>
			</div>
		<?php endif; ?>
		<?php $doc = array_values(array_filter($c['file'], function ($f) { return in_array($f['os'], ['licenza', 'impronte'], true); })); if ($doc || !empty($c['sorgente'])) : ?>
			<p><small>
				<?php foreach ($doc as $f) : ?><a href="<?php echo esc_url(home_url('/scarica/' . $f['nome'])); ?>" target="_blank" rel="noopener"><?php echo esc_html($t[$f['os']]); ?></a> · <?php endforeach; ?>
				<?php if (!empty($c['sorgente'])) : ?><a href="<?php echo esc_url($c['sorgente']); ?>" target="_blank" rel="noopener"><?php echo esc_html($t['sorgente']); ?></a><?php endif; ?>
			</small></p>
		<?php endif; ?>
		<p><small><?php echo esc_html($t['accetti']); ?><a href="mailto:<?php echo esc_attr(WOLMUTI_SW_SUPPORT); ?>"><?php echo esc_html(WOLMUTI_SW_SUPPORT); ?></a></small></p>
		<script>
		(function () {
			// Policy 31: si riconosce il sistema solo nel browser per proporre il file giusto; il dato non si invia e non si salva.
			var box = document.currentScript.parentNode, ua = navigator.userAgent, os = /Windows/.test(ua) ? 'windows' : /Mac OS X|Macintosh/.test(ua) && !/iPhone|iPad/.test(ua) ? 'macos' : /Linux|X11/.test(ua) && !/Android/.test(ua) ? 'linux' : '';
			var card = os && box.querySelector('.wd-card[data-os="' + os + '"]');
			if (!card) return;
			card.classList.add('wd-tuo');
			card.parentNode.insertBefore(card, card.parentNode.firstChild);
			box.querySelector('.wd-suggerito').hidden = false;
			function scegli(arch) {
				var b = card.querySelector('a.wd-btn[data-arch="' + arch + '"]');
				if (!b) return;
				card.querySelectorAll('a.wd-btn').forEach(function (x) { x.classList.remove('wd-primo'); });
				b.classList.add('wd-primo');
				b.parentNode.insertBefore(b, card.querySelector('a.wd-btn'));
			}
			if (/aarch64|arm64/i.test(ua)) scegli('arm64');
			if (navigator.userAgentData && navigator.userAgentData.getHighEntropyValues) {
				navigator.userAgentData.getHighEntropyValues(['architecture']).then(function (v) { if (v.architecture === 'arm') scegli('arm64'); }).catch(function () {});
			}
		})();
		</script>
	</div>
	<?php
	return ob_get_clean();
});
