<!--
  Content page of an A4 report: white page with the 3mdeb logo in the top
  left corner. A `#` heading becomes the running header in the top right
  corner, `##` and lower headings structure the page body.

  The report template sets this as the default layout, so content pages need
  no frontmatter.
-->

<template>
  <div class="slidev-layout report">
    <slot />
  </div>
</template>
