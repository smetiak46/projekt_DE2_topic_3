# GPS and IMU sensor unit

<h1>Úvod</h1>

<p align="justify">
Projekt GPS and IMU sensor unit je zameraný na vytvorenie senzorovej jednotky
pomocou mikropočítača Raspberry Pi Pico. Jednotka pozostáva z GPS modulu
NEO-6M, senzora MPU6050 a OLED displeja s rozlíšením 128x64. Cieľom projektu 
je získavať údaje o polohe a pohybe zariadenia, spracovať ich pomocou mikropočítača 
a zobrazovať namerané hodnoty na OLED displeji
</p>

<h2> Funkcia projektu </h2>

<ul>
    <li>meranie uhlovej rýchlosti pomocou gyroskopu,</li>
    <li>meranie zrýchlenia pomocou akcelerometra,</li>
    <li>získavanie údajov z GPS modulu NEO-6M,</li>
    <li>zobrazenie GPS fixu a dostupnosti GPS signálu,</li>
    <li>zobrazenie vybraných GPS údajov, napríklad rýchlosti alebo polohy,</li>
    <li>zobrazenie hodnôt gyroskopu a akcelerometra,</li>
    <li>zobrazenie výsledných údajov na OLED displeji.</li>
</ul>

<h1> Použité komponenty </h1>
<table>
  <tr>
    <th>č.</th>
    <th>Kopmonent</th>
    <th>Model</th>
    <th>Množstvo</th>
    <th>Funckia</th>
  </tr>
  <tr>
    <td>1</td>
    <td>Mikrokontrolér</td>
    <td>Raspberry Pi Pico W</td>
    <td>1</td>
    <td> Hlavná riadiaca jednotka </td>
  </tr>
  <tr>
    <td>2</td>
    <td>GPS Modul</td>
    <td>NEO-6M</td>
    <td>1</td>
    <td> GPS signál, latitude a longitude </td>
  </tr>
  <tr>
    <td>3</td>
    <td>Gyroskop &amp; Akcelerometer</td>
    <td>MPU-6050 (GY-521)</td>
    <td>1</td>
    <td> Meranie uhlovej rýchlosti a zrýchlenia </td>
  </tr>
  <tr>
    <td>4</td>
    <td>OLED Display</td>
    <td>SSD1306 (I2C, 128x64)</td>
    <td>1</td>
    <td> Zobrazovanie nameraných dát </td>
  </tr>
  <tr>
    <td>5</td>
    <td>Breadboard</td>
    <td>400/830 tie-points</td>
    <td>1</td>
    <td> Uloženie komponentov </td>
  </tr>
  <tr>
    <td>6</td>
    <td>Káble</td>
    <td>Dupont</td>
    <td>1 set</td>
    <td> Prepájanie komponentov </td>
  </tr>
  <tr>
    <td>7</td>
    <td>USB</td>
    <td>Micro-USB</td>
    <td>1</td>
    <td> Napájanie </td>
  </tr>
  <tr>
    <td>8</td>
    <td>Push Button</td>
    <td>Unknown</td>
    <td>1</td>
    <td> Prepínanie medzi výsledkami na OLEDe </td>
  </tr>
</table>

<h1> Použitý software </h1>

<ul>
    <li> Programovací jazyk - MicroPython 3 </li>
    <li> Použité knižnice -  time, machine, sh1106 </li>
    <li> Programovacie prostredie - Thonny, VSC </li>
</ul>

<h2>Softvér</h2>

<p>Firmvér je napísaný v jazyku <strong>MicroPython</strong> pre Raspberry Pi Pico a zabezpečuje čítanie senzorov, výpočet orientácie (dead-reckoning), zobrazovanie dát na OLED displeji a ukladanie záznamov do CSV súboru.</p>

<table>
  <thead>
    <tr>
      <th>Modul / Trieda</th>
      <th>Funkcia</th>
      <th>Popis</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>MPU_gyro</code> &amp; <code>MPU_ACC</code></td>
      <td>Ovládač IMU</td>
      <td>Komunikuje s MPU6050 cez I2C (<code>0x68</code>), vykoná úvodnú kalibráciu gyroskopu (200 vzoriek) a prevádza surové dáta na <code>deg/s</code> a <code>m/s²</code>.</td>
    </tr>
    <tr>
      <td><code>GPS</code></td>
      <td>Poloha a azimut</td>
      <td>Spracúva NMEA správy <code>$GPGGA</code>/<code>$GNGGA</code> cez UART (<code>9600 baud</code>), prevádza súradnice na desatinné stupne a vypočíta počiatočný azimut z dvoch spriemerovaných pozícií.</td>
    </tr>
    <tr>
      <td><code>Compass</code></td>
      <td>Odhad smeru</td>
      <td>Integruje dáta z osi Z gyroskopu (<code>time.ticks_ms()</code>) od počiatočného GPS azimutu a určuje aktuálny uhol natočenia a svetovú stranu.</td>
    </tr>
    <tr>
      <td><code>OLED</code> &amp; <code>PushButton</code></td>
      <td>Používateľské rozhranie</td>
      <td>Zobrazuje živú telemetriu na displeji SH1106 (<code>0x3C</code>) a prepína medzi 4 obrazovkami (<strong>GYRO</strong>, <strong>ACC</strong>, <strong>GPS</strong>, <strong>COMPASS</strong>) pomocou tlačidla na pine <code>GP15</code>.</td>
    </tr>
    <tr>
      <td><code>GPSLogger</code></td>
      <td>Zaznamenávanie dát</td>
      <td>Ukladá časovú značku, súradnice, azimut, svetovú stranu a zrýchlenie do súboru <code>gps_log.csv</code> pri každom platnom GPS fixe.</td>
    </tr>
  </tbody>
</table>

<h3>Potrebná knižnica</h3>
<ul>
  <li><a href="https://github.com/robert-hh/SH1106"><code>sh1106.py</code></a> — ovládač pre OLED displej (je potrebné nahrať do dosky spolu so súborom <code>main.py</code>).</li>
</ul>

<h1> Použité moduly </h1>

<h2>MPU6050</h2>

<ul>
    <li> senzor obsahujúci 3-osový gyroskop a 3-osový akcelerometer </li>
    <li> senzor zodpovedný za meranie zrýchlenia (akcelerometer) a uhlovú rýchlosť (gyroskop) v troch rozmeroch </li>
</ul>

<img src="fotky/MPU6050.png">

<h3> Použité vstupy/výstupy </h3>
<table>
<tr>
    <th>IN</th>
    <th>3V3</th>
  </tr>
  <tr>
    <th>GND</th>
    <th>GND</th>
  </tr>
  <tr>
    <th>OUT</th>
    <th>SCL</th>
  </tr>
   <tr>
    <th>OUT</th>
    <th>SDA</th>
  </tr>
</table>

<h2>NEO-6M</h2>

<ul>
    <li> NEO-6M je jednoduchý GPS prijímač </li>
    <li> slúži na získavanie údajov o polohe, rýchlosti a stave GPS signálu </li>
</ul> 

<img src="fotky/NEO-6M.png">

<h3> Použité vstupy/výstupy </h3>
<table>
<tr>
    <th>3V3</th>
    <th>PIN36</th>
  </tr>
  <tr>
    <th>GND</th>
    <th>GND</th>
  </tr>
  <tr>
    <th>IN</th>
    <th>RX</th>
  </tr>
  <tr>
    <th>OUT</th>
    <th>TX</th>
  </tr>
</table>

<h2> OLED displej </h2>

<ul>
    <li> OLED displej veľkosti 128x64 </li>
    <li> zobrazovanie údajov získaných z jednotlivých modulov </li>
</ul> 
  
  <h3> Použité vstupy/výstupy </h3>
<table>
<tr>
    <th>IN</th>
    <th>3V3</th>
  </tr>
  <tr>
    <th>GND</th>
    <th>GND</th>
  </tr>
  <tr>
    <th>OUT</th>
    <th>SCL</th>
  </tr>
   <tr>
    <th>OUT</th>
    <th>SDA</th>
  </tr>
</table>

<h1> Popis výsledného produktu </h1>
<p align="justify"> 
    Projekt predstavuje meraciu jednotku: GPS a IMU senzor, postavený na mikrokontroléri Raspberry Pi Pico a programovaný v jazyku MicroPython 3.
    Zariadenie využíva senzor MPU6050, ktorý komunikáciou cez I2C meria uhlovú rýchlosť gyroskopom a zrýchlenie akcelerometrom v troch osiach.
    GPS modul NEO-6M komunikuje s mikrokontrolérom cez UART a poskytuje informácie o aktuálnej polohe zariadenia vrátane zemepisnej šírky a dĺžky.
    Namerané údaje sa zobrazujú na OLED displeji, pričom používateľ môže pomocou tlačidla prepínať medzi tromi obrazovkami – gyroskopom, akcelerometrom a GPS.
    Na každej obrazovke sa zároveň zobrazuje stav GPS signálu, ktorý informuje o tom, či má modul platný GPS fix.
    V prípade nedostupného GPS signálu zariadenie zobrazí upozornenie namiesto neplatných súradníc. </p>

<h1> Progres projektu </h1>

<h2> 1.týždeň </h2>

<p> rozdelenie úloh medzi členov tímu, kontrola hardvéru, vytvorenie blokového schéma a schéma zapojenia</p>

<h3> Rozdelenie úloh </h3>
<ul>
    <li>Jozek - Gyroskop</li>
    <li>Kancian - Akcelerátor</li>
    <li>Nádvorník - GPS modul NEO-6M</li>
</ul>

<h3> Blokové schéma </h3>
<img src="fotky/blok.png">

<h3> Schéma zapojenia </h3>
<img src="fotky/schem_zap_final.png">

<h2> 2.týždeň </h2>

<ul>
    <li> vytvorenie classov pre jednotlivé moduly </li>
    <li> realizácia zapojenia modulu a zobrazenie jeho výstupných hodnôt </li>
</ul>

<h3> MPU6050 </h3>

<p> Zapojenie pre testovanie </p>
<img src="fotky/mpu6050.png">

<table>
<tr>
    <th>3V3</th>
    <th>PIN36</th>
  </tr>
  <tr>
    <th>GND</th>
    <th>GND</th>
  </tr>
  <tr>
    <th>SCL</th>
    <th>GP4</th>
  </tr>
   <tr>
    <th>SDA</th>
    <th>GP5</th>
  </tr>
</table>

<h4> Akcelerometer </h4>

<p> odkaz na kód pre modul akcelerometru:  <a href="codes/MPU_acc.py">MPU_acc</a> </p>

<h4> Gyroskop </h4>

<p> odkaz na kód pre modul gyroskopu: <a href="codes/MPU_gyro.py">MPU_gyro</a> </p>


<h3> GPS modul NEO-6M </h3>
<p>Zapojení pro testování</p>
<img src="fotky/Neo_test.png">
<p>Tabulka zapojení GPS modulu na mikroprocesor</p>
<table>
<tr>
    <th>IN</th>
    <th>3V3</th>
  </tr>
  <tr>
    <th>GND</th>
    <th>GND</th>
  </tr>
  <tr>
    <th>IN</th>
    <th>RX</th>
  </tr>
   <tr>
    <th>OUT</th>
    <th>TX</th>
  </tr>
</table>

<p> odkaz na kód pro modul GPS: <a href="codes/GPS_test.py">NEO-6M_test</a></p>

<h2> 3.týždeň </h2>
<p> prepojenie classov jednotlivých modulov do spoločného kódu, bugfixing </p>
<p> do budúcna v pláne odstániť druhý OLED displej a použiť encoder tlačítko pre výpis všetkých výsledkov na jeden OLED displej </p>

<p> odkaz na kód pro modul GPS: <a href="codes/GPS_IMU_senzor_testing.py">GPS_IMU testl</a></p>

<h2> 4.týždeň </h2>
<p> vylepšenie výsledného modulu z hľadiska inžinierskeho a ekonomického hľadiska </p>
<p> testovanie výsledného produktu, natočenie krátkeho ukážkového videa </p>
<p> odkaz na kód pro modul GPS: <a href="codes/model_button.py">GPS_IMU modul</a></p>

<h2> 5. týždeň </h2>
<p> pridanie kompasu, otestovanie doplneného prototypu </p>
<img src="fotky/zapojenie_DE2.jpg">

<table>
    <th>farba káblu</th>
    <th>zapojený pin</th>
  </tr>
  <tr>
    <th>čierna</th>
    <th>GND</th>
  </tr>
  <tr>
    <th>modrá</th>
    <th>SCL</th>
  </tr>
   <tr>
    <th>zelená</th>
    <th>SDA</th>
  </tr>
  <tr>
    <th>žltá</th>
    <th>RX</th>
  </tr>
   <tr>
    <th>oranžová</th>
    <th>TX</th>
  </tr>
   <tr>
    <th>červená</th>
    <th>VCC (3V3)</th>
  </tr>
    
</table>

<p> odkaz na kód pre prototyp doplnený o kompas: <a href="codes/Kubov_kompas.py">GPS_IMU modul + kompas</a></p>
<p> odkaz na kód pre prototyp doplnený o sledovač trasy: <a href="codes/gps_mapa.py">GPS_IMU modul + kompas</a></p>

<p>Odkaz na videa s ukázkou funkcí:</p>
<p><a href="https://youtube.com/shorts/mJeFgjIj0lU?feature=share">Ukázka kalibrace kompasu (záznam kamerou)</a></p>
<p><a href="https://youtu.be/Qgl6I2n3dpU">Ukázka kalibrace kompasu (záznam obrazovky)</a></p>
<p><a href="https://youtu.be/2AlyGHyeIIc">Ukázka sledovače tras</a></p>



