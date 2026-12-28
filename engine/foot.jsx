/* ---- start: checks the folder and fonts, builds, reports ---- */
(function () {
  var root = (new File($.fileName)).parent, i, miss = [], msg = '', ver = parseFloat(app.version);
  function pref() { try { return app.preferences.getPrefAsLong('Main Pref Section', 'Pref_SCRIPTING_FILE_NETWORK_SECURITY') === 1; } catch (e) { return false; } }
  if (!(new Folder(root.fsName + '/assets')).exists) { alert('The "assets" folder is not next to this script.\n\nUnzip the whole folder first, then run BUILD.jsx from inside the unzipped folder.'); return; }
  if (ver < 17) { alert('This project needs After Effects 2020 or newer. This is version ' + app.version + '.'); return; }
  function has(ps) { try { if (!app.fonts) return null; var f = app.fonts.getFontsByPostScriptName(ps), k; for (k = 0; k < f.length; k++) if (!f[k].isSubstitute) return true; return false; } catch (e) { return null; } }
  /* fonts: install the bundled files for this user when After Effects does not have them */
  for (i = 0; i < MG.FONTFILES.length; i++) if (has(MG.FONTFILES[i][0]) !== true) miss.push(MG.FONTFILES[i]);
  if (miss.length && pref()) { var win = /Win/i.test($.os), dir = new Folder(win ? (Folder.userData.parent.fsName + '/Local/Microsoft/Windows/Fonts') : '~/Library/Fonts'); try { if (!dir.exists) dir.create(); for (i = 0; i < miss.length; i++) { var src = new File(root.fsName + '/fonts/' + miss[i][1]), dst = new File(dir.fsName + '/' + miss[i][1]); if (!dst.exists) src.copy(dst.fsName); if (win) system.callSystem('cmd.exe /c reg add "HKCU\\Software\\Microsoft\\Windows NT\\CurrentVersion\\Fonts" /v "' + miss[i][0] + ' (TrueType)" /t REG_SZ /d "' + dst.fsName + '" /f'); } } catch (e) { MG.log('fonts: ' + e.message); } }
  app.beginUndoGroup('Build film');
  var ok = false, film = null;
  if (MG.strict) { film = FILM_MAIN(); ok = true; } else { try { film = FILM_MAIN(); ok = true; } catch (e) { MG.log('line ' + e.line + ': ' + e.message); } }
  app.endUndoGroup();
  var L = MG.logs(), F = MG.current();
  if (ok) { msg = 'The film is ready.\n\nPress the spacebar to preview it. It is already in the Render Queue: press Render there.'; if (F && F.badFonts && F.badFonts.length) msg += '\n\nFONTS: After Effects is not using these yet: ' + F.badFonts.join(', ') + '\nInstall the files in the "fonts" folder (select all, right-click, Install), restart After Effects and run BUILD.jsx again.'; } else msg = 'The film could not be finished.';
  if (L.length) { msg += '\n\nNotes (send this to the person or agent who made the film):\n' + L.slice(0, 8).join('\n'); }
  alert(msg);
})();
