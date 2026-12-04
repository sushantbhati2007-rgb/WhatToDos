container 
use to keep your web page content centered and responsive. 
It provides a fixed-width container that adapts to different screen sizes,
ensuring that your content looks good on all devices.

container-fluid
use to create a full-width container that spans the entire width of the viewport.
if you want to your page content to take up the entire width of the screen, 
regardless of the device or screen size.


 for disabled form controls, you can use the disabled attribute on form elements.
{% comment %} 
  <div class="container">
    <form>
  <fieldset disabled>
    <legend>Disabled fieldset example</legend>
    <div class="mb-3">
      <label for="disabledTextInput" class="form-label">Disabled input</label>
      <input type="text" id="disabledTextInput" class="form-control" placeholder="DisableD SUSHANT">
    </div>
    <div class="mb-3">
      <label for="disabledSelect" class="form-label">Disabled select menu</label>
      <select id="disabledSelect" class="form-select">
        <option>Disabled select(SUSHANT)</option>
      </select>
    </div>
    <div class="mb-3">
      <div class="form-check">
        <input class="form-check-input" type="checkbox" id="disabledFieldsetCheck" disabled>
        <label class="form-check-label" for="disabledFieldsetCheck">
          Can’t check this
        </label>
      </div>
    </div>
    <button type="submit" class="btn btn-primary">Submit</button>
  </fieldset>
</form>
</div> {% endcomment %}