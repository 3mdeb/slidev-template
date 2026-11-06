<!--
  First page of an A4 report: the dark 3mdeb cover with the title block in
  the upper half and the company details in the bottom band.

  Usage, in the first page of a document with `format: report`:
```md
---
format: report
layout: report-cover
---

## Report title

### Subtitle

### v0.1.0
```
-->

<template>
  <div class="slidev-layout report-cover">
    <div class="report-cover-title">
      <slot />
    </div>
    <div class="report-cover-company">
      <p><b>3mdeb Sp. z o.o.</b></p>
      <p>ul. Piastowska 7 / 20A</p>
      <p>80-332 Gdańsk, Poland</p>
      <p>TAX ID: PL5842812770</p>
    </div>
    <div class="report-cover-links">
      <a href="https://3mdeb.com">
        <img src="/report/monitor.svg" alt="" />
        <span>Website</span>
      </a>
      <a href="https://3mdeb.com/about-us/">
        <img src="/report/website.svg" alt="" />
        <span>About Us</span>
      </a>
    </div>
  </div>
</template>
